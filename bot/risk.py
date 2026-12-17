"""Pre-trade risk checks and Decimal quantization for options orders."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import Sequence

from bot.config import RiskConfig
from derive_py.data_types.generated_models import Direction, Instrument, Order, Position


@dataclass(frozen=True)
class RiskDecision:
    """Result of evaluating an order intent against pre-trade risk limits."""

    allowed: bool
    reason: str
    quantized_amount: Decimal | None = None
    quantized_price: Decimal | None = None


def quantize_step(value: Decimal, step: Decimal, *, rounding: str = ROUND_DOWN) -> Decimal:
    """Quantize a Decimal down (or half-up) to an exact multiple of `step`."""
    if step <= Decimal("0"):
        return value
    return (value / step).to_integral_value(rounding=rounding) * step


class RiskGuard:
    """Deterministic pre-trade risk validator for options orders."""

    def __init__(self, config: RiskConfig):
        self.config = config

    def check_order(
        self,
        *,
        instrument: Instrument,
        direction: Direction,
        amount: Decimal,
        limit_price: Decimal,
        reduce_only: bool,
        current_position_amount: Decimal,
        open_orders: Sequence[Order],
        free_margin_usd: Decimal | None = None,
        is_under_liquidation: bool = False,
    ) -> RiskDecision:
        """Validate size, price, notional, position caps, open-order count, and margin."""
        if is_under_liquidation:
            return RiskDecision(False, "Subaccount is under liquidation")

        if amount <= Decimal("0"):
            return RiskDecision(False, f"Order amount must be positive, got {amount}")

        if limit_price <= Decimal("0"):
            return RiskDecision(False, f"Limit price must be positive, got {limit_price}")

        amount_step = Decimal(str(instrument.amount_step))
        tick_size = Decimal(str(instrument.tick_size))
        min_amount = Decimal(str(instrument.minimum_amount))
        max_amount = Decimal(str(instrument.maximum_amount))

        q_amount = quantize_step(amount, amount_step, rounding=ROUND_DOWN)
        q_price = quantize_step(limit_price, tick_size, rounding=ROUND_HALF_UP)

        if q_amount < min_amount:
            return RiskDecision(
                False,
                f"Quantized amount {q_amount} is below instrument minimum {min_amount}",
            )
        if q_amount > max_amount:
            return RiskDecision(
                False,
                f"Quantized amount {q_amount} exceeds instrument maximum {max_amount}",
            )
        if q_price <= Decimal("0"):
            return RiskDecision(False, f"Quantized price {q_price} must be positive")

        if q_amount > self.config.max_order_size:
            return RiskDecision(
                False,
                f"Order amount {q_amount} exceeds max_order_size {self.config.max_order_size}",
            )

        notional = q_amount * q_price
        if notional > self.config.max_notional_per_order_usd:
            return RiskDecision(
                False,
                f"Order notional ${notional} exceeds max_notional_per_order_usd "
                f"${self.config.max_notional_per_order_usd}",
            )

        if len(open_orders) >= self.config.max_total_open_orders:
            return RiskDecision(
                False,
                f"Open order count {len(open_orders)} reached max_total_open_orders "
                f"{self.config.max_total_open_orders}",
            )

        signed_delta = q_amount if direction == Direction.buy else -q_amount
        projected_pos = current_position_amount + signed_delta
        is_reducing = abs(projected_pos) < abs(current_position_amount)

        if not reduce_only and not is_reducing:
            if abs(projected_pos) > self.config.max_position_per_instrument:
                return RiskDecision(
                    False,
                    f"Projected position {projected_pos} exceeds max_position_per_instrument "
                    f"{self.config.max_position_per_instrument}",
                )

            if free_margin_usd is not None and free_margin_usd < self.config.min_free_margin_usd:
                return RiskDecision(
                    False,
                    f"Free margin ${free_margin_usd} is below min_free_margin_usd "
                    f"${self.config.min_free_margin_usd}",
                )

        return RiskDecision(
            allowed=True,
            reason="ok",
            quantized_amount=q_amount,
            quantized_price=q_price,
        )


def position_for(positions: Sequence[Position], instrument_name: str) -> Position | None:
    """Return the Position object for `instrument_name`, or None if flat."""
    for pos in positions:
        if pos.instrument_name == instrument_name:
            return pos
    return None


def position_amount_for(positions: Sequence[Position], instrument_name: str) -> Decimal:
    """Extract the signed position size for `instrument_name` (0 if flat)."""
    pos = position_for(positions, instrument_name)
    return Decimal(str(pos.amount)) if pos is not None else Decimal("0")


def position_avg_price_for(positions: Sequence[Position], instrument_name: str) -> Decimal | None:
    """Extract the average entry price for `instrument_name`, or None if flat."""
    pos = position_for(positions, instrument_name)
    if pos is None or Decimal(str(pos.amount)) == Decimal("0"):
        return None
    try:
        price = Decimal(str(pos.average_price))
        return price if price > Decimal("0") else None
    except Exception:
        return None
