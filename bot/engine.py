"""Async WebSocket execution engine for the Derive v3 options trading bot."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import signal
import time
from decimal import Decimal

from bot.config import BotConfig
from bot.risk import RiskGuard, position_amount_for, position_avg_price_for
from bot.strategy import AnyTickerSnapshot, MarketSnapshot, OptionStrategy, OrderIntent
from bot.universe import (
    ResolvedManager,
    filter_active_options,
    resolve_option_manager_for_underlyings,
    select_nearest_expiry_otm_options,
    validate_subaccount_for_underlyings,
)
from derive_py import WebSocketClient
from derive_py.data_types import ConnectionState
from derive_py.data_types.channel_models import OrderbookPayloadDoc, TickerSlimPayload
from derive_py.data_types.generated_models import Instrument, Order, Position
from derive_py.exceptions import CredentialsRequired


class OptionsBotEngine:
    """Connects to Derive over WebSocket, streams options market data, and executes strategy intents."""

    def __init__(
        self,
        config: BotConfig,
        strategy: OptionStrategy,
        *,
        client: WebSocketClient | None = None,
        logger: logging.Logger | None = None,
    ):
        self.config = config
        self.strategy = strategy
        self._client = client
        self.log = logger or logging.getLogger("derive.options_bot")
        self.risk = RiskGuard(config.risk)

        self._stop_event = asyncio.Event()
        self._resync_event = asyncio.Event()
        self._event_queue: asyncio.Queue[str] = asyncio.Queue(maxsize=2048)

        self._resolved_manager: ResolvedManager | None = None
        self._instruments: dict[str, Instrument] = {}
        self._tickers: dict[str, AnyTickerSnapshot] = {}
        self._orderbooks: dict[str, OrderbookPayloadDoc] = {}
        self._positions: list[Position] = []
        self._open_orders: list[Order] = []
        self._last_tick_at: dict[str, float] = {}
        self._error_backoff_until: dict[str, float] = {}
        self._consecutive_errors: dict[str, int] = {}
        self._saw_reconnect = False
        self._has_subaccount = False
        self._session_start_value: Decimal | None = None
        self._circuit_breaker_tripped: bool = False

        # Stats for observability & testing
        self.ticks_processed: int = 0
        self.intents_executed: int = 0
        self.intents_rejected: int = 0

    def request_stop(self) -> None:
        """Signal the engine loop to stop gracefully."""
        self._stop_event.set()

    def _on_state_change(self, state: ConnectionState) -> None:
        self.log.info("WebSocket state -> %s", state)
        if state is ConnectionState.RECONNECTING:
            self._saw_reconnect = True
        elif state is ConnectionState.CONNECTED and self._saw_reconnect:
            self._saw_reconnect = False
            self.log.warning("Reconnected after drop: scheduling account & book resync")
            self._resync_event.set()

    def _on_private_orders(self, orders: list[Order]) -> None:
        if orders:
            self._resync_event.set()

    def _on_private_trades(self, trades: list) -> None:
        if trades:
            self.log.info("Private fill received (%d trade(s)) -> scheduling immediate resync", len(trades))
            self._resync_event.set()

    def _enqueue_instrument(self, instrument_name: str) -> None:
        with contextlib.suppress(asyncio.QueueFull):
            self._event_queue.put_nowait(instrument_name)

    def _make_ticker_cb(self, instrument_name: str):
        def _cb(payload: TickerSlimPayload) -> None:
            self._tickers[instrument_name] = payload.instrument_ticker
            self._enqueue_instrument(instrument_name)

        return _cb

    def _make_book_cb(self, instrument_name: str):
        def _cb(book: OrderbookPayloadDoc) -> None:
            self._orderbooks[instrument_name] = book
            self._enqueue_instrument(instrument_name)

        return _cb

    async def _resync_account_state(self, client: WebSocketClient) -> None:
        if not self._has_subaccount:
            return
        sub = client.active_subaccount
        await sub.refresh()
        self._open_orders = await sub.orders.list_open()
        self._positions = await sub.positions.list()

        try:
            current_value = Decimal(str(sub.state.subaccount_value))
        except Exception:
            current_value = None

        if current_value is not None:
            if self._session_start_value is None:
                self._session_start_value = current_value
            session_pnl = current_value - self._session_start_value
            max_loss = self.config.risk.max_session_loss_usd
            if max_loss > Decimal("0") and session_pnl <= -max_loss and not self._circuit_breaker_tripped:
                self._circuit_breaker_tripped = True
                self.log.critical(
                    "CIRCUIT BREAKER TRIPPED: session PnL $%.2f <= -$%.2f — "
                    "blocking new risk-increasing orders and cancelling bot orders",
                    session_pnl,
                    max_loss,
                )
                if not self.config.dry_run:
                    try:
                        await sub.orders.cancel_by_label(label=self.config.order_label_prefix)
                    except Exception as exc:
                        self.log.error("Circuit breaker cancel_by_label failed: %s", exc)

        self.log.info(
            "Synced subaccount %s: %d open order(s), %d position(s), value=$%s, free_margin=$%s",
            sub.id,
            len(self._open_orders),
            len(self._positions),
            sub.state.subaccount_value,
            self._free_margin_usd(client),
        )

    def _free_margin_usd(self, client: WebSocketClient) -> Decimal | None:
        if not self._has_subaccount:
            return None
        state = client.active_subaccount.state
        try:
            return Decimal(str(state.subaccount_value)) - Decimal(str(state.initial_margin))
        except Exception:
            return None

    async def _execute_intent(self, client: WebSocketClient, intent: OrderIntent) -> None:
        if intent.action == "cancel":
            if not intent.order_id:
                return
            if self.config.dry_run:
                self.log.info(
                    "[DRY-RUN] CANCEL %s order_id=%s (%s)",
                    intent.instrument_name,
                    intent.order_id,
                    intent.reason,
                )
                self.intents_executed += 1
                return
            await client.active_subaccount.orders.cancel(
                instrument_name=intent.instrument_name,
                order_id=intent.order_id,
            )
            self._open_orders = [o for o in self._open_orders if o.order_id != intent.order_id]
            self.intents_executed += 1
            return

        if intent.action == "cancel_by_label":
            label = intent.label or self.config.order_label_prefix
            if self.config.dry_run:
                self.log.info(
                    "[DRY-RUN] CANCEL_BY_LABEL label=%s instrument=%s (%s)",
                    label,
                    intent.instrument_name,
                    intent.reason,
                )
                self.intents_executed += 1
                return
            await client.active_subaccount.orders.cancel_by_label(
                label=label,
                instrument_name=intent.instrument_name or None,
            )
            self.intents_executed += 1
            return

        if intent.action == "place":
            if self._circuit_breaker_tripped and not intent.reduce_only:
                self.intents_rejected += 1
                self.log.warning(
                    "Circuit breaker active: blocked non-reducing order %s %s %s",
                    intent.direction,
                    intent.amount,
                    intent.instrument_name,
                )
                return

            inst = self._instruments.get(intent.instrument_name)
            if inst is None or intent.direction is None or intent.amount is None or intent.limit_price is None:
                self.intents_rejected += 1
                self.log.warning("Invalid place intent dropped: %s", intent)
                return

            pos_amt = position_amount_for(self._positions, intent.instrument_name)
            is_liq = (
                bool(client.active_subaccount.state.is_under_liquidation)
                if self._has_subaccount
                else False
            )
            decision = self.risk.check_order(
                instrument=inst,
                direction=intent.direction,
                amount=intent.amount,
                limit_price=intent.limit_price,
                reduce_only=intent.reduce_only,
                current_position_amount=pos_amt,
                open_orders=self._open_orders,
                free_margin_usd=self._free_margin_usd(client),
                is_under_liquidation=is_liq,
            )
            if not decision.allowed or decision.quantized_amount is None or decision.quantized_price is None:
                self.intents_rejected += 1
                self.log.warning(
                    "RiskGuard blocked %s %s %s @ $%s: %s",
                    intent.direction,
                    intent.amount,
                    intent.instrument_name,
                    intent.limit_price,
                    decision.reason,
                )
                return

            label = intent.label or self.config.order_label_prefix
            if self.config.dry_run:
                self.log.info(
                    "[DRY-RUN] PLACE %s %s %s @ $%s (%s, tif=%s, label=%s) — %s",
                    intent.direction,
                    decision.quantized_amount,
                    intent.instrument_name,
                    decision.quantized_price,
                    intent.order_type,
                    intent.time_in_force,
                    label,
                    intent.reason,
                )
                self.intents_executed += 1
                return

            resp = await client.active_subaccount.orders.create(
                instrument_name=intent.instrument_name,
                direction=intent.direction,
                amount=decision.quantized_amount,
                limit_price=decision.quantized_price,
                max_fee=self.config.risk.max_fee,
                order_type=intent.order_type,
                time_in_force=intent.time_in_force,
                reduce_only=intent.reduce_only,
                label=label,
            )
            self._open_orders.append(resp.order)
            self.intents_executed += 1
            self.log.info(
                "PLACED order_id=%s status=%s %s %s %s @ $%s",
                resp.order.order_id,
                resp.order.order_status,
                intent.direction,
                resp.order.amount,
                intent.instrument_name,
                resp.order.limit_price,
            )

    async def _process_instrument_tick(self, client: WebSocketClient, instrument_name: str) -> None:
        now = time.monotonic()
        if now < self._error_backoff_until.get(instrument_name, 0.0):
            return
        last = self._last_tick_at.get(instrument_name, 0.0)
        if now - last < self.config.tick_cooldown_sec:
            return
        self._last_tick_at[instrument_name] = now

        inst = self._instruments.get(instrument_name)
        if inst is None:
            return

        snapshot = MarketSnapshot(
            instrument=inst,
            ticker=self._tickers.get(instrument_name),
            orderbook=self._orderbooks.get(instrument_name),
            position_amount=position_amount_for(self._positions, instrument_name),
            open_orders=tuple(self._open_orders),
            timestamp_ms=int(time.time() * 1000),
            position_avg_price=position_avg_price_for(self._positions, instrument_name),
        )
        self.ticks_processed += 1
        intents = self.strategy.on_tick(snapshot)
        self._write_jsonl_record(snapshot, intents)
        for intent in intents:
            try:
                await self._execute_intent(client, intent)
                self._consecutive_errors.pop(instrument_name, None)
            except Exception as exc:
                err_count = self._consecutive_errors.get(instrument_name, 0) + 1
                self._consecutive_errors[instrument_name] = err_count
                backoff = min(30.0, 2.0 ** min(err_count, 5))
                self._error_backoff_until[instrument_name] = time.monotonic() + backoff
                self.log.error(
                    "Failed to execute %s on %s (backoff %.0fs, attempt %d): %s",
                    intent.action,
                    instrument_name,
                    backoff,
                    err_count,
                    exc,
                )
                break

    def _write_jsonl_record(self, snapshot: MarketSnapshot, intents: list[OrderIntent]) -> None:
        if self.config.log_file is None:
            return
        import json

        from msgspec import UNSET

        ticker = snapshot.ticker
        pricing = getattr(ticker, "option_pricing", None) if ticker is not None else None
        if pricing is UNSET:
            pricing = None

        record = {
            "ts_ms": snapshot.timestamp_ms,
            "instrument": snapshot.instrument.instrument_name,
            "underlying": snapshot.instrument.base_currency,
            "index_price": str(ticker.index_price) if ticker is not None else None,
            "mark_price": str(ticker.mark_price) if ticker is not None else None,
            "best_bid": str(ticker.best_bid_price) if ticker is not None else None,
            "best_ask": str(ticker.best_ask_price) if ticker is not None else None,
            "iv": str(pricing.iv) if pricing is not None else None,
            "delta": str(pricing.delta) if pricing is not None else None,
            "position": str(snapshot.position_amount),
            "intents": [
                {
                    "action": i.action,
                    "direction": str(i.direction) if i.direction is not None else None,
                    "amount": str(i.amount) if i.amount is not None else None,
                    "limit_price": str(i.limit_price) if i.limit_price is not None else None,
                    "tif": str(i.time_in_force),
                    "reduce_only": i.reduce_only,
                    "reason": i.reason,
                }
                for i in intents
            ],
        }
        self.config.log_file.parent.mkdir(parents=True, exist_ok=True)
        with self.config.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")

    async def run(self, *, duration_sec: float | None = None) -> None:
        """Start the bot, stream options data, execute strategy intents, and shut down cleanly."""
        client = self._client or WebSocketClient.from_env(env_file=self.config.env_file)
        owns_client = self._client is None

        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            with contextlib.suppress(NotImplementedError):
                loop.add_signal_handler(sig, self.request_stop)

        await client.connect(on_state_change=self._on_state_change)
        try:
            # 1. Resolve Risk Universe & Manager for all configured underlyings
            underlyings = self.config.active_underlyings
            universes = await client.markets.get_risk_universes()
            try:
                sub = client.active_subaccount
                self._has_subaccount = True
                self._resolved_manager = validate_subaccount_for_underlyings(
                    sub.state,
                    universes,
                    underlyings=underlyings,
                )
                self.log.info(
                    "Validated subaccount %s for %s -> universe=%s (id=%d), manager_id=%d (%s)",
                    sub.id,
                    ", ".join(underlyings),
                    self._resolved_manager.universe_name,
                    self._resolved_manager.risk_universe_id,
                    self._resolved_manager.manager_id,
                    self._resolved_manager.margin_type,
                )
            except (CredentialsRequired, RuntimeError) as exc:
                if not self.config.dry_run:
                    raise RuntimeError(
                        "Live mode requires an authenticated subaccount. "
                        "Configure DERIVE_WALLET, DERIVE_SESSION_KEY/DERIVE_KEYSTORE, and DERIVE_SUBACCOUNT_ID."
                    ) from exc
                self._has_subaccount = False
                self._resolved_manager = resolve_option_manager_for_underlyings(
                    universes,
                    underlyings=underlyings,
                    collateral=self.config.collateral,
                    margin_type=self.config.margin_type,
                )
                self.log.info(
                    "Dry-run (public data mode) for %s: resolved universe=%s (id=%d), manager_id=%d (%s)",
                    ", ".join(underlyings),
                    self._resolved_manager.universe_name,
                    self._resolved_manager.risk_universe_id,
                    self._resolved_manager.manager_id,
                    self._resolved_manager.margin_type,
                )

            if self._has_subaccount and not self.config.dry_run and self.config.cancel_on_disconnect:
                await client.set_cancel_on_disconnect(True)
                self.log.info("Enabled cancel-on-disconnect on wallet")

            await self._resync_account_state(client)

            # 2. Select active options in the resolved risk universe across all underlyings
            all_options = list(client.markets.option_instruments_cache.values())
            selected: list[Instrument] = []
            if self.config.option_filter.instruments:
                wanted = set(self.config.option_filter.instruments)
                selected = [
                    i
                    for i in all_options
                    if i.instrument_name in wanted
                    and i.risk_universe_id == self._resolved_manager.risk_universe_id
                ]
            else:
                spot_by_ccy: dict[str, Decimal] = {}
                if self.config.option_filter.max_dte_days <= 1.5:
                    currencies = await client.markets.get_all_currencies()
                    spot_by_ccy = {
                        c.currency.upper(): Decimal(str(c.spot_price))
                        for c in currencies
                        if c.spot_price is not None
                    }

                for u in underlyings:
                    if u in spot_by_ccy and self.config.option_filter.max_dte_days <= 1.5:
                        per_side = max(1, self.config.option_filter.max_instruments // 2)
                        u_opts = select_nearest_expiry_otm_options(
                            all_options,
                            underlying=u,
                            spot_price=spot_by_ccy[u],
                            risk_universe_id=self._resolved_manager.risk_universe_id,
                            min_dte_days=self.config.option_filter.min_dte_days,
                            max_dte_days=self.config.option_filter.max_dte_days,
                            strikes_per_side=per_side,
                        )
                    else:
                        u_opts = filter_active_options(
                            all_options,
                            underlying=u,
                            risk_universe_id=self._resolved_manager.risk_universe_id,
                            option_type=self.config.option_filter.option_type,
                            min_dte_days=self.config.option_filter.min_dte_days,
                            max_dte_days=self.config.option_filter.max_dte_days,
                            limit=self.config.option_filter.max_instruments,
                        )
                    selected.extend(u_opts)

            if not selected:
                raise RuntimeError(
                    f"No active {', '.join(underlyings)} options matched filter in "
                    f"risk_universe_id={self._resolved_manager.risk_universe_id}."
                )

            self._instruments = {i.instrument_name: i for i in selected}
            self.log.info(
                "Tracking %d option(s) in %s mode: %s",
                len(selected),
                "DRY-RUN" if self.config.dry_run else "LIVE",
                ", ".join(self._instruments.keys()),
            )
            self.strategy.on_start(selected)

            # 3. Subscribe to ticker_slim + orderbook for each option (plus private fills/orders if authenticated)
            if self._has_subaccount:
                sub_id_str = str(client.active_subaccount.id)
                await client.private_channels.orders_by_subaccount_id(
                    subaccount_id=sub_id_str,
                    callback=self._on_private_orders,
                )
                await client.private_channels.trades_by_subaccount_id(
                    subaccount_id=sub_id_str,
                    callback=self._on_private_trades,
                )
                self.log.info("Subscribed to private orders & trades channels for subaccount %s", sub_id_str)

            for inst_name in self._instruments:
                await client.public_channels.ticker_slim_interval_by_instrument_name(
                    instrument_name=inst_name,
                    interval=self.config.ticker_interval_ms,
                    callback=self._make_ticker_cb(inst_name),
                )
                await client.public_channels.orderbook_group_depth_by_instrument_name(
                    instrument_name=inst_name,
                    group=self.config.orderbook_group,
                    depth=self.config.orderbook_depth,
                    callback=self._make_book_cb(inst_name),
                )

            # 4. Event loop
            deadline = time.monotonic() + duration_sec if duration_sec is not None else None
            last_account_sync = time.monotonic()
            while not self._stop_event.is_set():
                now_mono = time.monotonic()
                periodic_sync_due = (
                    self._has_subaccount
                    and self.config.account_sync_interval_sec > 0
                    and (now_mono - last_account_sync) >= self.config.account_sync_interval_sec
                )
                if self._resync_event.is_set() or periodic_sync_due:
                    self._resync_event.clear()
                    try:
                        await self._resync_account_state(client)
                    except Exception as exc:
                        self.log.warning("Account state resync failed: %s", exc)
                    last_account_sync = time.monotonic()

                timeout = 0.5
                if deadline is not None:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    timeout = min(timeout, remaining)

                try:
                    inst_name = await asyncio.wait_for(self._event_queue.get(), timeout=timeout)
                except asyncio.TimeoutError:
                    continue

                await self._process_instrument_tick(client, inst_name)

        finally:
            self.strategy.on_stop()
            if (
                self._has_subaccount
                and not self.config.dry_run
                and self.config.cancel_all_on_exit
            ):
                try:
                    res = await client.active_subaccount.orders.cancel_by_label(
                        label=self.config.order_label_prefix
                    )
                    self.log.info("Cancelled bot-labeled orders on exit: %s", res)
                except Exception as exc:
                    self.log.warning("Failed to cancel orders on exit: %s", exc)
            if owns_client:
                await client.disconnect()
