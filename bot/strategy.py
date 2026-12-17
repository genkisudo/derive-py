"""Pluggable strategy interface and example passive options quoter."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Sequence

from derive_py.data_types.channel_models import (
    OrderbookPayloadDoc,
)
from derive_py.data_types.channel_models import (
    TickerSlimSnapshot as ChannelTickerSlimSnapshot,
)
from derive_py.data_types.generated_models import (
    Direction,
    Instrument,
    Order,
    OrderType,
    TickerSlimSnapshot,
    TimeInForce,
)

IntentAction = Literal["place", "cancel", "cancel_by_label"]
AnyTickerSnapshot = TickerSlimSnapshot | ChannelTickerSlimSnapshot


@dataclass(frozen=True)
class MarketSnapshot:
    """Point-in-time market and account view passed to a strategy on each update."""

    instrument: Instrument
    ticker: AnyTickerSnapshot | None
    orderbook: OrderbookPayloadDoc | None
    position_amount: Decimal
    open_orders: tuple[Order, ...]
    timestamp_ms: int
    position_avg_price: Decimal | None = None


@dataclass(frozen=True)
class OrderIntent:
    """Declarative action returned by a strategy and executed by OptionsBotEngine."""

    action: IntentAction
    instrument_name: str
    direction: Direction | None = None
    amount: Decimal | None = None
    limit_price: Decimal | None = None
    order_type: OrderType = OrderType.limit
    time_in_force: TimeInForce = TimeInForce.post_only
    reduce_only: bool = False
    label: str = ""
    order_id: str | None = None
    reason: str = ""


class OptionStrategy(ABC):
    """Base class for custom Derive v3 options trading strategies.

    Subclass this and implement `on_tick(snapshot)` to return a list of `OrderIntent`s.
    """

    name: str = "base-option-strategy"

    def on_start(self, instruments: Sequence[Instrument]) -> None:
        """Called once before the event loop starts."""

    @abstractmethod
    def on_tick(self, snapshot: MarketSnapshot) -> list[OrderIntent]:
        """Compute desired order intents from the latest option market snapshot."""

    def on_stop(self) -> None:
        """Called once during graceful shutdown."""


@dataclass
class PassiveOptionQuoterConfig:
    """Parameters for the built-in PassiveOptionQuoterStrategy."""

    order_size: Decimal = Decimal("0.1")
    edge_bps: Decimal = Decimal("500")  # 5% away from mark price by default (safe passive quoting)
    reprice_threshold_bps: Decimal = Decimal("100")  # Only cancel/replace if target moves >1%
    inventory_skew_bps: Decimal = Decimal("50")  # Skew quotes per unit of inventory
    quote_bid: bool = True
    quote_ask: bool = True
    label: str = "optbot-quoter"


class PassiveOptionQuoterStrategy(OptionStrategy):
    """Example strategy: maintains passive post-only bid/ask quotes around option mark price.

    Useful as a starting template or for testing the bot pipeline on testnet.
    """

    name = "passive-option-quoter"

    def __init__(self, config: PassiveOptionQuoterConfig | None = None):
        self.config = config or PassiveOptionQuoterConfig()

    def _target_prices(self, mark_price: Decimal, position: Decimal) -> tuple[Decimal, Decimal]:
        bps = Decimal("10000")
        half_spread = self.config.edge_bps / bps
        skew = (position * self.config.inventory_skew_bps) / bps
        bid_price = mark_price * (Decimal("1") - half_spread - skew)
        ask_price = mark_price * (Decimal("1") + half_spread - skew)
        return bid_price, ask_price

    def _needs_reprice(self, existing_price: Decimal, target_price: Decimal) -> bool:
        if target_price <= Decimal("0"):
            return True
        diff_bps = (abs(existing_price - target_price) / target_price) * Decimal("10000")
        return diff_bps >= self.config.reprice_threshold_bps

    def on_tick(self, snapshot: MarketSnapshot) -> list[OrderIntent]:
        if snapshot.ticker is None:
            return []

        mark_price = Decimal(str(snapshot.ticker.mark_price))
        if mark_price <= Decimal("0"):
            return []

        inst_name = snapshot.instrument.instrument_name
        min_size = Decimal(str(snapshot.instrument.minimum_amount))
        size = max(self.config.order_size, min_size)

        bid_target, ask_target = self._target_prices(mark_price, snapshot.position_amount)
        intents: list[OrderIntent] = []

        my_orders = [
            o
            for o in snapshot.open_orders
            if o.instrument_name == inst_name and (not self.config.label or o.label == self.config.label)
        ]
        open_bids = [o for o in my_orders if o.direction == Direction.buy]
        open_asks = [o for o in my_orders if o.direction == Direction.sell]

        if self.config.quote_bid and bid_target > Decimal("0"):
            if len(open_bids) == 1 and not self._needs_reprice(Decimal(str(open_bids[0].limit_price)), bid_target):
                pass
            else:
                for o in open_bids:
                    intents.append(
                        OrderIntent(
                            action="cancel",
                            instrument_name=inst_name,
                            order_id=o.order_id,
                            reason="reprice bid",
                        )
                    )
                intents.append(
                    OrderIntent(
                        action="place",
                        instrument_name=inst_name,
                        direction=Direction.buy,
                        amount=size,
                        limit_price=bid_target,
                        order_type=OrderType.limit,
                        time_in_force=TimeInForce.post_only,
                        label=self.config.label,
                        reason=f"passive bid around mark ${mark_price}",
                    )
                )

        if self.config.quote_ask and ask_target > Decimal("0"):
            if len(open_asks) == 1 and not self._needs_reprice(Decimal(str(open_asks[0].limit_price)), ask_target):
                pass
            else:
                for o in open_asks:
                    intents.append(
                        OrderIntent(
                            action="cancel",
                            instrument_name=inst_name,
                            order_id=o.order_id,
                            reason="reprice ask",
                        )
                    )
                intents.append(
                    OrderIntent(
                        action="place",
                        instrument_name=inst_name,
                        direction=Direction.sell,
                        amount=size,
                        limit_price=ask_target,
                        order_type=OrderType.limit,
                        time_in_force=TimeInForce.post_only,
                        label=self.config.label,
                        reason=f"passive ask around mark ${mark_price}",
                    )
                )

        return intents
