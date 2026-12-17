"""Event-driven JSONL replay backtester for Derive v3 options strategies."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable, Sequence

from bot.config import RiskConfig
from bot.risk import RiskGuard
from bot.strategy import MarketSnapshot, OptionStrategy, OrderIntent
from derive_py.data_types.generated_models import AssetType, Direction, TimeInForce

_OPTION_NAME_RE = re.compile(r"^([A-Z0-9]+)-(\d{8})-([0-9.]+)-([CP])$")


@dataclass(frozen=True)
class BacktestConfig:
    """Simulation parameters for realistic 0DTE options replay."""

    initial_equity_usd: Decimal = Decimal("10000")
    maker_fee_rate: Decimal = Decimal("0.0001")  # 1 bps of underlying / capped by option mark
    taker_fee_rate: Decimal = Decimal("0.0003")  # 3 bps
    mark_fee_cap_rate: Decimal = Decimal("0.125")  # Derive 12.5% of option mark price cap
    ioc_slippage_bps: Decimal = Decimal("50")  # Extra slippage on IOC fills if ask/bid missing
    risk: RiskConfig = field(default_factory=RiskConfig)


@dataclass(frozen=True)
class SimulatedFill:
    """Single simulated trade execution during backtest replay."""

    ts_ms: int
    instrument_name: str
    direction: Direction
    amount: Decimal
    price: Decimal
    fee_usd: Decimal
    is_taker: bool
    realized_pnl_usd: Decimal
    reason: str


@dataclass
class BacktestResult:
    """Summary performance statistics produced by BacktestEngine.run()."""

    ticks_replayed: int
    fills: list[SimulatedFill]
    initial_equity_usd: Decimal
    final_equity_usd: Decimal
    realized_pnl_usd: Decimal
    unrealized_pnl_usd: Decimal
    total_fees_usd: Decimal
    max_drawdown_usd: Decimal
    max_drawdown_pct: Decimal
    open_positions: dict[str, tuple[Decimal, Decimal]]  # instrument -> (signed_amount, avg_price)

    @property
    def total_pnl_usd(self) -> Decimal:
        return self.final_equity_usd - self.initial_equity_usd

    @property
    def closing_trades(self) -> list[SimulatedFill]:
        return [f for f in self.fills if f.realized_pnl_usd != Decimal("0")]

    @property
    def win_rate(self) -> Decimal | None:
        closed = self.closing_trades
        if not closed:
            return None
        wins = sum(1 for f in closed if f.realized_pnl_usd > Decimal("0"))
        return (Decimal(wins) / Decimal(len(closed))).quantize(Decimal("0.0001"))


@dataclass
class _SimOrder:
    order_id: str
    instrument_name: str
    direction: Direction
    amount: Decimal
    limit_price: Decimal
    label: str
    reduce_only: bool
    reason: str


@dataclass
class _SimPosition:
    instrument_name: str
    amount: Decimal = Decimal("0")
    average_price: Decimal = Decimal("0")


def parse_option_instrument(instrument_name: str) -> SimpleNamespace | None:
    """Construct a lightweight Instrument-compatible stub from a Derive option name (e.g. BTC-20261218-47000-C)."""
    m = _OPTION_NAME_RE.match(instrument_name.upper())
    if not m:
        return None
    underlying, ymd, strike, side = m.groups()
    # Derive options expire at 08:00 UTC on the date in the symbol
    dt = datetime.strptime(ymd, "%Y%m%d").replace(hour=8, minute=0, second=0, tzinfo=timezone.utc)
    tick = "1" if underlying == "BTC" else "0.1"
    step = "0.01" if underlying == "BTC" else "0.1"
    return SimpleNamespace(
        instrument_name=instrument_name.upper(),
        instrument_type=AssetType.option,
        base_currency=underlying,
        risk_universe_id=1,
        is_active=True,
        tick_size=tick,
        amount_step=step,
        minimum_amount=step,
        maximum_amount="1000",
        option_details=SimpleNamespace(
            expiry=int(dt.timestamp()),
            option_type=side,
            strike=strike,
        ),
    )


def load_jsonl_ticks(path: Path) -> list[dict]:
    """Load JSONL tick records created by OptionsBotEngine (--log-file), sorted by ts_ms."""
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    rows.sort(key=lambda r: int(r["ts_ms"]))
    return rows


class BacktestEngine:
    """Replays recorded Derive JSONL ticks through any OptionStrategy + RiskGuard."""

    def __init__(self, strategy: OptionStrategy, config: BacktestConfig | None = None):
        self.strategy = strategy
        self.config = config or BacktestConfig()
        self.risk = RiskGuard(self.config.risk)

    def _compute_fee(
        self,
        *,
        amount: Decimal,
        option_price: Decimal,
        index_price: Decimal,
        is_taker: bool,
    ) -> Decimal:
        rate = self.config.taker_fee_rate if is_taker else self.config.maker_fee_rate
        raw_fee = rate * index_price * amount
        cap_fee = self.config.mark_fee_cap_rate * option_price * amount
        return min(raw_fee, cap_fee).quantize(Decimal("0.0001"))

    def run(self, ticks: Iterable[dict]) -> BacktestResult:
        """Execute chronological replay over `ticks` and return BacktestResult."""
        instruments: dict[str, SimpleNamespace] = {}
        positions: dict[str, _SimPosition] = {}
        open_orders: dict[str, _SimOrder] = {}
        last_marks: dict[str, Decimal] = {}
        fills: list[SimulatedFill] = []

        cash = self.config.initial_equity_usd
        realized_pnl = Decimal("0")
        total_fees = Decimal("0")
        peak_equity = self.config.initial_equity_usd
        max_dd = Decimal("0")
        max_dd_pct = Decimal("0")
        next_oid = 1
        ticks_replayed = 0

        def _apply_fill(
            *,
            ts_ms: int,
            inst_name: str,
            direction: Direction,
            amount: Decimal,
            price: Decimal,
            index_price: Decimal,
            is_taker: bool,
            reason: str,
        ) -> None:
            nonlocal cash, realized_pnl, total_fees
            fee = self._compute_fee(
                amount=amount,
                option_price=price,
                index_price=index_price,
                is_taker=is_taker,
            )
            total_fees += fee
            pos = positions.setdefault(inst_name, _SimPosition(instrument_name=inst_name))
            signed_qty = amount if direction == Direction.buy else -amount
            trade_realized = Decimal("0")

            # Cash flow: buying option pays premium; selling option receives premium
            cash -= signed_qty * price
            cash -= fee

            if pos.amount == Decimal("0") or (pos.amount > 0 and signed_qty > 0) or (pos.amount < 0 and signed_qty < 0):
                new_abs = abs(pos.amount) + amount
                pos.average_price = (
                    (abs(pos.amount) * pos.average_price + amount * price) / new_abs
                    if new_abs > 0
                    else Decimal("0")
                )
                pos.amount += signed_qty
            else:
                # Closing / reducing existing position
                closed_qty = min(abs(pos.amount), amount)
                if pos.amount < 0:
                    # Closing a short: profit = (entry - buy_price) * qty
                    trade_realized = (pos.average_price - price) * closed_qty
                else:
                    # Closing a long: profit = (sell_price - entry) * qty
                    trade_realized = (price - pos.average_price) * closed_qty
                realized_pnl += trade_realized
                remaining = pos.amount + signed_qty
                if remaining == Decimal("0"):
                    pos.amount = Decimal("0")
                    pos.average_price = Decimal("0")
                elif (remaining > 0) != (pos.amount > 0):
                    # Flipped side
                    pos.amount = remaining
                    pos.average_price = price
                else:
                    pos.amount = remaining

            fills.append(
                SimulatedFill(
                    ts_ms=ts_ms,
                    instrument_name=inst_name,
                    direction=direction,
                    amount=amount,
                    price=price,
                    fee_usd=fee,
                    is_taker=is_taker,
                    realized_pnl_usd=trade_realized,
                    reason=reason,
                )
            )

        def _equity_now() -> tuple[Decimal, Decimal]:
            # Mark-to-market value of open option positions (long = +qty*mark, short = -qty*mark)
            pos_mtm = Decimal("0")
            unrealized = Decimal("0")
            for name, pos in positions.items():
                if pos.amount == Decimal("0"):
                    continue
                mark = last_marks.get(name, pos.average_price)
                pos_mtm += pos.amount * mark
                if pos.amount < 0:
                    unrealized += (pos.average_price - mark) * abs(pos.amount)
                else:
                    unrealized += (mark - pos.average_price) * abs(pos.amount)
            return cash + pos_mtm, unrealized

        for row in ticks:
            inst_name = str(row["instrument"])
            inst = instruments.get(inst_name)
            if inst is None:
                parsed = parse_option_instrument(inst_name)
                if parsed is None:
                    continue
                instruments[inst_name] = parsed
                inst = parsed

            ts_ms = int(row["ts_ms"])
            mark_raw = row.get("mark_price")
            if mark_raw is None:
                continue
            mark_price = Decimal(str(mark_raw))
            index_price = Decimal(str(row.get("index_price") or "0"))
            best_bid = Decimal(str(row.get("best_bid") or "0"))
            best_ask = Decimal(str(row.get("best_ask") or "0"))
            last_marks[inst_name] = mark_price
            ticks_replayed += 1

            # 1. Check resting passive orders for fills on this tick
            filled_ids: list[str] = []
            for oid, order in list(open_orders.items()):
                if order.instrument_name != inst_name:
                    continue
                if order.direction == Direction.sell and best_bid >= order.limit_price and best_bid > Decimal("0"):
                    _apply_fill(
                        ts_ms=ts_ms,
                        inst_name=inst_name,
                        direction=Direction.sell,
                        amount=order.amount,
                        price=order.limit_price,
                        index_price=index_price,
                        is_taker=False,
                        reason=order.reason,
                    )
                    filled_ids.append(oid)
                elif order.direction == Direction.buy and best_ask > Decimal("0") and best_ask <= order.limit_price:
                    _apply_fill(
                        ts_ms=ts_ms,
                        inst_name=inst_name,
                        direction=Direction.buy,
                        amount=order.amount,
                        price=order.limit_price,
                        index_price=index_price,
                        is_taker=False,
                        reason=order.reason,
                    )
                    filled_ids.append(oid)
            for oid in filled_ids:
                open_orders.pop(oid, None)

            # 2. Build MarketSnapshot and call strategy.on_tick()
            pricing = (
                SimpleNamespace(iv=row["iv"], delta=row["delta"])
                if row.get("iv") is not None and row.get("delta") is not None
                else None
            )
            ticker = SimpleNamespace(
                index_price=str(index_price),
                mark_price=str(mark_price),
                best_bid_price=str(best_bid),
                best_ask_price=str(best_ask),
                option_pricing=pricing,
            )
            pos = positions.get(inst_name)
            pos_amt = pos.amount if pos is not None else Decimal("0")
            pos_avg = pos.average_price if (pos is not None and pos.amount != Decimal("0")) else None

            snap = MarketSnapshot(
                instrument=inst,  # type: ignore[arg-type]
                ticker=ticker,  # type: ignore[arg-type]
                orderbook=None,
                position_amount=pos_amt,
                open_orders=tuple(open_orders.values()),  # type: ignore[arg-type]
                timestamp_ms=ts_ms,
                position_avg_price=pos_avg,
            )
            intents: Sequence[OrderIntent] = self.strategy.on_tick(snap)

            # 3. Execute intents through RiskGuard
            equity_now, _ = _equity_now()
            for intent in intents:
                if intent.action == "cancel" and intent.order_id:
                    open_orders.pop(intent.order_id, None)
                elif intent.action == "cancel_by_label":
                    for oid in [
                        k
                        for k, o in open_orders.items()
                        if o.label == intent.label
                        and (not intent.instrument_name or o.instrument_name == intent.instrument_name)
                    ]:
                        open_orders.pop(oid, None)
                elif intent.action == "place":
                    if intent.direction is None or intent.amount is None or intent.limit_price is None:
                        continue
                    decision = self.risk.check_order(
                        instrument=inst,  # type: ignore[arg-type]
                        direction=intent.direction,
                        amount=intent.amount,
                        limit_price=intent.limit_price,
                        reduce_only=intent.reduce_only,
                        current_position_amount=pos_amt,
                        open_orders=list(open_orders.values()),  # type: ignore[arg-type]
                        free_margin_usd=equity_now,
                    )
                    if not decision.allowed or decision.quantized_amount is None or decision.quantized_price is None:
                        continue

                    if intent.time_in_force == TimeInForce.ioc:
                        # Fill immediately if limit crosses top-of-book (or mark + slippage)
                        slip = self.config.ioc_slippage_bps / Decimal("10000")
                        if intent.direction == Direction.buy:
                            exec_px = best_ask if best_ask > Decimal("0") else mark_price * (Decimal("1") + slip)
                            if exec_px <= decision.quantized_price:
                                _apply_fill(
                                    ts_ms=ts_ms,
                                    inst_name=inst_name,
                                    direction=Direction.buy,
                                    amount=decision.quantized_amount,
                                    price=exec_px,
                                    index_price=index_price,
                                    is_taker=True,
                                    reason=intent.reason,
                                )
                        else:
                            exec_px = best_bid if best_bid > Decimal("0") else mark_price * (Decimal("1") - slip)
                            if exec_px >= decision.quantized_price and exec_px > Decimal("0"):
                                _apply_fill(
                                    ts_ms=ts_ms,
                                    inst_name=inst_name,
                                    direction=Direction.sell,
                                    amount=decision.quantized_amount,
                                    price=exec_px,
                                    index_price=index_price,
                                    is_taker=True,
                                    reason=intent.reason,
                                )
                    else:
                        oid = f"sim-{next_oid}"
                        next_oid += 1
                        open_orders[oid] = _SimOrder(
                            order_id=oid,
                            instrument_name=inst_name,
                            direction=intent.direction,
                            amount=decision.quantized_amount,
                            limit_price=decision.quantized_price,
                            label=intent.label,
                            reduce_only=intent.reduce_only,
                            reason=intent.reason,
                        )

            # 4. Update drawdown tracking
            eq, _ = _equity_now()
            if eq > peak_equity:
                peak_equity = eq
            dd = peak_equity - eq
            if dd > max_dd:
                max_dd = dd
                if peak_equity > Decimal("0"):
                    max_dd_pct = (dd / peak_equity).quantize(Decimal("0.0001"))

        final_eq, final_unrealized = _equity_now()
        open_pos_summary = {
            k: (p.amount, p.average_price) for k, p in positions.items() if p.amount != Decimal("0")
        }
        return BacktestResult(
            ticks_replayed=ticks_replayed,
            fills=fills,
            initial_equity_usd=self.config.initial_equity_usd,
            final_equity_usd=final_eq.quantize(Decimal("0.01")),
            realized_pnl_usd=realized_pnl.quantize(Decimal("0.01")),
            unrealized_pnl_usd=final_unrealized.quantize(Decimal("0.01")),
            total_fees_usd=total_fees.quantize(Decimal("0.0001")),
            max_drawdown_usd=max_dd.quantize(Decimal("0.01")),
            max_drawdown_pct=max_dd_pct,
            open_positions=open_pos_summary,
        )
