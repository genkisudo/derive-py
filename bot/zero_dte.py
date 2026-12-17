"""Short 0DTE delta-targeted strangle strategy for BTC and ETH options on Derive v3."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from msgspec import UNSET

from bot.regime import RegimeConfig, RegimeDecision, VolatilityRegimeTracker
from bot.strategy import MarketSnapshot, OptionStrategy, OrderIntent
from derive_py.data_types.generated_models import (
    Direction,
    OrderType,
    TimeInForce,
)


@dataclass
class ZeroDTEStrangleConfig:
    """Parameters for the Short 0DTE Delta-Targeted Strangle strategy."""

    # Per-underlying contract size overrides (falls back to `default_order_size`)
    order_size_by_underlying: dict[str, Decimal] = field(
        default_factory=lambda: {"BTC": Decimal("0.01"), "ETH": Decimal("0.1")}
    )
    default_order_size: Decimal = Decimal("0.1")

    # Delta targeting for short OTM call & put selection
    target_delta_min: Decimal = Decimal("0.10")
    target_delta_max: Decimal = Decimal("0.20")
    max_delta_stop: Decimal = Decimal("0.45")  # Emergency stop-loss if |delta| spikes

    # Minimum option mark price (USD) to avoid selling dust strikes
    min_option_price: Decimal = Decimal("1.0")

    # Exit rules
    take_profit_decay_pct: Decimal = Decimal("0.50")  # Close at 50% decay (mark <= 0.50 * entry)
    stop_loss_multiple: Decimal = Decimal("2.0")  # Stop-loss at 2.0x entry price

    # Time-to-expiry cutoffs (in minutes before 08:00 UTC settlement)
    no_new_entries_minutes_before_expiry: float = 60.0
    flatten_minutes_before_expiry: float = 15.0

    # Pricing & execution
    entry_edge_bps: Decimal = Decimal("50")  # Passive sell slightly above mark (+0.5%)
    reprice_threshold_bps: Decimal = Decimal("150")  # Re-quote resting entry if target shifts >1.5%
    exit_slippage_bps: Decimal = Decimal("300")  # Aggressive IOC buy cap (+3% above ask/mark)
    label: str = "optbot-0dte"

    # IV-vs-RV volatility regime filter & trend-based asymmetric delta skew
    regime: RegimeConfig = field(default_factory=RegimeConfig)

    def order_size_for(self, underlying: str) -> Decimal:
        return self.order_size_by_underlying.get(underlying.upper(), self.default_order_size)


class ZeroDTEStrangleStrategy(OptionStrategy):
    """Short 0DTE delta-targeted strangle for BTC and ETH options.

    - Regime filter: Tracks rolling realized vol (RV) from `index_price` ticks, gates new entries
      on `IV / RV >= min_iv_rv_ratio`, and skews call vs. put delta bands based on underlying trend.
    - Entries: Passive `post_only` limit SELL on one OTM call and one OTM put per underlying
      within the active (optionally trend-skewed) delta band.
    - Take-profit: Passive `post_only` `reduce_only` BUY when mark price decays by
      `take_profit_decay_pct` (default 50%).
    - Stop-loss: Aggressive `ioc` `reduce_only` BUY when mark price reaches
      `stop_loss_multiple` (default 2.0x entry) or `|delta| >= max_delta_stop`.
    - Time cutoffs: Stops opening new entries `< 60m` before expiry and auto-flattens
      all remaining short legs with aggressive `ioc` `reduce_only` BUY `< 15m` before expiry.
    """

    name = "zero-dte-strangle"

    def __init__(self, config: ZeroDTEStrangleConfig | None = None):
        self.config = config or ZeroDTEStrangleConfig()
        self.regime_tracker = VolatilityRegimeTracker(self.config.regime)
        self.last_regime_by_underlying: dict[str, RegimeDecision] = {}
        # Tracks active (underlying, side) -> instrument_name so we only hold/quote 1 strike per side
        self._active_leg: dict[tuple[str, str], str] = {}

    @staticmethod
    def _option_side(snapshot: MarketSnapshot) -> str | None:
        details = snapshot.instrument.option_details
        if details is UNSET or details is None:
            return None
        ot = details.option_type
        return str(ot.value if hasattr(ot, "value") else ot).upper()

    @staticmethod
    def _minutes_to_expiry(snapshot: MarketSnapshot) -> float | None:
        details = snapshot.instrument.option_details
        if details is UNSET or details is None:
            return None
        now_sec = snapshot.timestamp_ms / 1000.0
        return (details.expiry - now_sec) / 60.0

    @staticmethod
    def _abs_delta(snapshot: MarketSnapshot) -> Decimal | None:
        if snapshot.ticker is None:
            return None
        pricing = snapshot.ticker.option_pricing
        if pricing is UNSET or pricing is None:
            return None
        try:
            return abs(Decimal(str(pricing.delta)))
        except Exception:
            return None

    @staticmethod
    def _implied_vol(snapshot: MarketSnapshot) -> Decimal | None:
        if snapshot.ticker is None:
            return None
        pricing = snapshot.ticker.option_pricing
        if pricing is UNSET or pricing is None:
            return None
        iv_raw = getattr(pricing, "iv", None)
        if iv_raw is UNSET or iv_raw is None:
            return None
        try:
            return Decimal(str(iv_raw))
        except Exception:
            return None

    @staticmethod
    def _index_price(snapshot: MarketSnapshot) -> Decimal | None:
        if snapshot.ticker is None:
            return None
        idx_raw = getattr(snapshot.ticker, "index_price", None)
        if idx_raw is UNSET or idx_raw is None:
            return None
        try:
            return Decimal(str(idx_raw))
        except Exception:
            return None

    def _aggressive_buy_price(self, snapshot: MarketSnapshot, mark_price: Decimal) -> Decimal:
        """Compute an aggressive IOC buy limit price above ask/mark for fast exits."""
        ref = mark_price
        if snapshot.ticker is not None and snapshot.ticker.best_ask_price not in (None, UNSET, "", "0"):
            ask = Decimal(str(snapshot.ticker.best_ask_price))
            if ask > ref:
                ref = ask
        slip = Decimal("1") + (self.config.exit_slippage_bps / Decimal("10000"))
        return ref * slip

    def _passive_sell_price(self, snapshot: MarketSnapshot, mark_price: Decimal) -> Decimal:
        """Compute a passive post-only sell limit price at or slightly above mark / best bid."""
        edge = Decimal("1") + (self.config.entry_edge_bps / Decimal("10000"))
        target = mark_price * edge
        tick = Decimal(str(snapshot.instrument.tick_size))
        if snapshot.ticker is not None and snapshot.ticker.best_bid_price not in (None, UNSET, "", "0"):
            best_bid = Decimal(str(snapshot.ticker.best_bid_price))
            # Never cross the best bid when posting post_only
            if target <= best_bid:
                target = best_bid + tick
        return target

    def _passive_buy_price(self, snapshot: MarketSnapshot, mark_price: Decimal) -> Decimal:
        """Compute a passive post-only buy limit price at or below mark / best ask."""
        target = mark_price
        tick = Decimal(str(snapshot.instrument.tick_size))
        if snapshot.ticker is not None and snapshot.ticker.best_ask_price not in (None, UNSET, "", "0"):
            best_ask = Decimal(str(snapshot.ticker.best_ask_price))
            if best_ask > tick and target >= best_ask:
                target = best_ask - tick
        return max(target, tick)

    def _needs_reprice(self, existing_price: Decimal, target_price: Decimal) -> bool:
        if target_price <= Decimal("0"):
            return True
        diff_bps = (abs(existing_price - target_price) / target_price) * Decimal("10000")
        return diff_bps >= self.config.reprice_threshold_bps

    def _cancel_orders(self, orders, inst_name: str, reason: str) -> list[OrderIntent]:
        return [
            OrderIntent(
                action="cancel",
                instrument_name=inst_name,
                order_id=o.order_id,
                reason=reason,
            )
            for o in orders
        ]

    def on_tick(self, snapshot: MarketSnapshot) -> list[OrderIntent]:
        if snapshot.ticker is None:
            return []

        inst = snapshot.instrument
        inst_name = inst.instrument_name
        underlying = inst.base_currency.upper()

        # Always feed underlying index_price into the rolling RV & trend tracker
        idx_price = self._index_price(snapshot)
        if idx_price is not None:
            self.regime_tracker.record_price(underlying, snapshot.timestamp_ms / 1000.0, idx_price)

        side = self._option_side(snapshot)
        mins_left = self._minutes_to_expiry(snapshot)
        if side not in ("C", "P") or mins_left is None or mins_left <= 0:
            return []

        mark_price = Decimal(str(snapshot.ticker.mark_price))
        if mark_price <= Decimal("0"):
            return []

        abs_delta = self._abs_delta(snapshot)
        implied_vol = self._implied_vol(snapshot)
        leg_key = (underlying, side)

        my_orders = [
            o
            for o in snapshot.open_orders
            if o.instrument_name == inst_name and (not self.config.label or o.label == self.config.label)
        ]

        # --- 1. Manage existing SHORT position (position_amount < 0) ---
        if snapshot.position_amount < Decimal("0"):
            self._active_leg[leg_key] = inst_name
            close_size = abs(snapshot.position_amount)
            entry_price = snapshot.position_avg_price

            # 1a. Pre-expiry auto-flatten (< 15m to settlement)
            if mins_left <= self.config.flatten_minutes_before_expiry:
                intents = self._cancel_orders(my_orders, inst_name, "pre-expiry flatten")
                intents.append(
                    OrderIntent(
                        action="place",
                        instrument_name=inst_name,
                        direction=Direction.buy,
                        amount=close_size,
                        limit_price=self._aggressive_buy_price(snapshot, mark_price),
                        order_type=OrderType.limit,
                        time_in_force=TimeInForce.ioc,
                        reduce_only=True,
                        label=self.config.label,
                        reason=f"0DTE auto-flatten ({mins_left:.1f}m to expiry)",
                    )
                )
                return intents

            # 1b. Stop-loss: price >= 2.0x entry OR |delta| >= max_delta_stop
            hit_price_stop = (
                entry_price is not None
                and mark_price >= entry_price * self.config.stop_loss_multiple
            )
            hit_delta_stop = abs_delta is not None and abs_delta >= self.config.max_delta_stop
            if hit_price_stop or hit_delta_stop:
                stop_reason = (
                    f"stop-loss mark ${mark_price} >= {self.config.stop_loss_multiple}x entry ${entry_price}"
                    if hit_price_stop
                    else f"delta stop-loss |delta|={abs_delta} >= {self.config.max_delta_stop}"
                )
                intents = self._cancel_orders(my_orders, inst_name, stop_reason)
                intents.append(
                    OrderIntent(
                        action="place",
                        instrument_name=inst_name,
                        direction=Direction.buy,
                        amount=close_size,
                        limit_price=self._aggressive_buy_price(snapshot, mark_price),
                        order_type=OrderType.limit,
                        time_in_force=TimeInForce.ioc,
                        reduce_only=True,
                        label=self.config.label,
                        reason=stop_reason,
                    )
                )
                return intents

            # 1c. Take-profit: mark <= entry * (1 - take_profit_decay_pct) (e.g. 50% decay)
            if entry_price is not None:
                tp_threshold = entry_price * (Decimal("1") - self.config.take_profit_decay_pct)
                if mark_price <= tp_threshold:
                    tp_price = self._passive_buy_price(snapshot, mark_price)
                    open_buys = [o for o in my_orders if o.direction == Direction.buy]
                    if len(open_buys) == 1 and not self._needs_reprice(
                        Decimal(str(open_buys[0].limit_price)), tp_price
                    ):
                        return []
                    intents = self._cancel_orders(my_orders, inst_name, "reprice take-profit")
                    intents.append(
                        OrderIntent(
                            action="place",
                            instrument_name=inst_name,
                            direction=Direction.buy,
                            amount=close_size,
                            limit_price=tp_price,
                            order_type=OrderType.limit,
                            time_in_force=TimeInForce.post_only,
                            reduce_only=True,
                            label=self.config.label,
                            reason=f"take-profit mark ${mark_price} <= ${tp_threshold} (50% decay)",
                        )
                    )
                    return intents

            # Position healthy and between TP and SL — cancel any stray entry sells
            stray_sells = [o for o in my_orders if o.direction == Direction.sell]
            return self._cancel_orders(stray_sells, inst_name, "cancel stray entry order while short")

        # --- 2. Flat on this instrument: manage entries ---
        if self._active_leg.get(leg_key) == inst_name and not my_orders:
            del self._active_leg[leg_key]

        # 2a. Entry time cutoff (< 60m to expiry): cancel any resting entry orders
        if mins_left <= self.config.no_new_entries_minutes_before_expiry:
            if self._active_leg.get(leg_key) == inst_name:
                del self._active_leg[leg_key]
            return self._cancel_orders(
                my_orders,
                inst_name,
                f"no new entries ({mins_left:.1f}m <= {self.config.no_new_entries_minutes_before_expiry:.0f}m cutoff)",
            )

        # 2b. IV-vs-RV volatility regime gate & asymmetric delta skew
        regime = self.regime_tracker.evaluate(
            underlying=underlying,
            implied_vol=implied_vol,
            base_delta_min=self.config.target_delta_min,
            base_delta_max=self.config.target_delta_max,
        )
        self.last_regime_by_underlying[underlying] = regime
        if not regime.allow_new_entries:
            if my_orders:
                if self._active_leg.get(leg_key) == inst_name:
                    del self._active_leg[leg_key]
                return self._cancel_orders(my_orders, inst_name, f"regime block: {regime.reason}")
            return []

        d_min, d_max = regime.call_delta_range if side == "C" else regime.put_delta_range

        # 2c. Check if this strike is in active (skewed) delta band & above min price
        in_delta_band = abs_delta is not None and d_min <= abs_delta <= d_max
        if not in_delta_band or mark_price < self.config.min_option_price:
            if my_orders:
                if self._active_leg.get(leg_key) == inst_name:
                    del self._active_leg[leg_key]
                return self._cancel_orders(
                    my_orders,
                    inst_name,
                    f"strike outside target delta [{d_min},{d_max}]/price (|delta|={abs_delta}, mark=${mark_price})",
                )
            return []

        # 2d. Only hold/quote one leg per (underlying, side)
        existing_leg = self._active_leg.get(leg_key)
        if existing_leg is not None and existing_leg != inst_name:
            return []

        # 2e. Place or maintain passive post-only SELL entry
        self._active_leg[leg_key] = inst_name
        min_size = Decimal(str(inst.minimum_amount))
        size = max(self.config.order_size_for(underlying), min_size)
        sell_price = self._passive_sell_price(snapshot, mark_price)

        open_sells = [o for o in my_orders if o.direction == Direction.sell]
        if len(open_sells) == 1 and not self._needs_reprice(
            Decimal(str(open_sells[0].limit_price)), sell_price
        ):
            return []

        intents = self._cancel_orders(my_orders, inst_name, "reprice 0DTE entry")
        intents.append(
            OrderIntent(
                action="place",
                instrument_name=inst_name,
                direction=Direction.sell,
                amount=size,
                limit_price=sell_price,
                order_type=OrderType.limit,
                time_in_force=TimeInForce.post_only,
                reduce_only=False,
                label=self.config.label,
                reason=(
                    f"0DTE short {underlying} {side} |delta|={abs_delta:.3f} "
                    f"[{d_min}-{d_max}] mark=${mark_price} ({regime.reason})"
                ),
            )
        )
        return intents
