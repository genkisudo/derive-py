"""Modular Derive v3 options trading bot framework."""

from bot.backtest import (
    BacktestConfig,
    BacktestEngine,
    BacktestResult,
    SimulatedFill,
    load_jsonl_ticks,
)
from bot.config import BotConfig, OptionFilterConfig, RiskConfig
from bot.engine import OptionsBotEngine
from bot.regime import RegimeConfig, RegimeDecision, VolatilityRegimeTracker
from bot.risk import RiskDecision, RiskGuard
from bot.strategy import (
    MarketSnapshot,
    OptionStrategy,
    OrderIntent,
    PassiveOptionQuoterConfig,
    PassiveOptionQuoterStrategy,
)
from bot.universe import (
    ResolvedManager,
    RiskUniverseError,
    filter_active_options,
    list_option_managers,
    resolve_option_manager,
    resolve_option_manager_for_underlyings,
    select_nearest_expiry_otm_options,
    validate_subaccount_for_options,
    validate_subaccount_for_underlyings,
)
from bot.zero_dte import ZeroDTEStrangleConfig, ZeroDTEStrangleStrategy

__all__ = [
    "BacktestConfig",
    "BacktestEngine",
    "BacktestResult",
    "BotConfig",
    "MarketSnapshot",
    "OptionFilterConfig",
    "OptionStrategy",
    "OptionsBotEngine",
    "OrderIntent",
    "PassiveOptionQuoterConfig",
    "PassiveOptionQuoterStrategy",
    "RegimeConfig",
    "RegimeDecision",
    "ResolvedManager",
    "RiskConfig",
    "RiskDecision",
    "RiskGuard",
    "RiskUniverseError",
    "SimulatedFill",
    "VolatilityRegimeTracker",
    "ZeroDTEStrangleConfig",
    "ZeroDTEStrangleStrategy",
    "filter_active_options",
    "list_option_managers",
    "load_jsonl_ticks",
    "resolve_option_manager",
    "resolve_option_manager_for_underlyings",
    "select_nearest_expiry_otm_options",
    "validate_subaccount_for_options",
    "validate_subaccount_for_underlyings",
]
