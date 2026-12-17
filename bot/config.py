"""Configuration models for the Derive v3 options trading bot."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Literal

OptionSideFilter = Literal["C", "P", "ALL"]


@dataclass(frozen=True)
class RiskConfig:
    """Pre-trade risk limits enforced by RiskGuard before any order is sent."""

    max_order_size: Decimal = Decimal("1")
    max_position_per_instrument: Decimal = Decimal("5")
    max_total_open_orders: int = 10
    max_notional_per_order_usd: Decimal = Decimal("2500")
    max_fee: Decimal = Decimal("100")
    min_free_margin_usd: Decimal = Decimal("100")
    max_session_loss_usd: Decimal = Decimal("500")


@dataclass(frozen=True)
class OptionFilterConfig:
    """Criteria for selecting active option contracts to trade."""

    underlying: str = "ETH"
    option_type: OptionSideFilter = "ALL"
    min_dte_days: float = 1.0
    max_dte_days: float = 30.0
    max_instruments: int = 3
    instruments: tuple[str, ...] = ()


@dataclass(frozen=True)
class BotConfig:
    """Top-level runtime configuration for the Derive options trading bot."""

    underlying: str = "ETH"
    underlyings: tuple[str, ...] = ()
    collateral: str = "USDC"
    margin_type: str | None = None  # e.g. "SM" or "PM2" (None = any matching manager)
    dry_run: bool = True
    cancel_on_disconnect: bool = True
    cancel_all_on_exit: bool = True
    order_label_prefix: str = "optbot"
    ticker_interval_ms: Literal[100, 1000] = 1000
    orderbook_group: Literal[1, 10, 100] = 1
    orderbook_depth: Literal[1, 10, 20, 100] = 10
    tick_cooldown_sec: float = 1.0
    account_sync_interval_sec: float = 5.0
    env_file: Path | None = None
    log_file: Path | None = None
    option_filter: OptionFilterConfig = field(default_factory=OptionFilterConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)

    @property
    def active_underlyings(self) -> tuple[str, ...]:
        """Normalized tuple of underlyings to trade (e.g. ('BTC', 'ETH'))."""
        if self.underlyings:
            return tuple(u.upper() for u in self.underlyings)
        return (self.underlying.upper(),)

    @property
    def option_family(self) -> str:
        """Primary option family name as listed in RiskUniverseManager.instruments (e.g. 'ETH-OPTION')."""
        return f"{self.active_underlyings[0]}-OPTION"

    @property
    def option_families(self) -> tuple[str, ...]:
        """All option family names required by this bot configuration."""
        return tuple(f"{u}-OPTION" for u in self.active_underlyings)
