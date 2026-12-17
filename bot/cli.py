"""CLI entrypoint for the Derive v3 options trading bot (`python -m bot`)."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import time
from decimal import Decimal
from pathlib import Path

from msgspec import UNSET

from bot.backtest import BacktestConfig, BacktestEngine, load_jsonl_ticks
from bot.config import BotConfig, OptionFilterConfig, RiskConfig
from bot.engine import OptionsBotEngine
from bot.regime import RegimeConfig
from bot.strategy import PassiveOptionQuoterConfig, PassiveOptionQuoterStrategy
from bot.universe import filter_active_options, list_option_managers, resolve_option_manager
from bot.zero_dte import ZeroDTEStrangleConfig, ZeroDTEStrangleStrategy
from derive_py import HTTPClient
from derive_py.data_types import Chain, ClientConfig
from derive_py.data_types.generated_models import AssetType


def _setup_logging(verbose: bool = False) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def _public_http_client(chain_name: str) -> HTTPClient:
    chain = Chain[chain_name.upper()]
    return HTTPClient(ClientConfig(chain=chain))


def cmd_universes(args: argparse.Namespace) -> int:
    client = _public_http_client(args.chain)
    universes = client.markets.get_risk_universes()
    managers = list_option_managers(universes, underlying=args.underlying)

    print(f"\nNon-fallback Risk Universes & Managers for options (chain={args.chain.upper()}):")
    for m in managers:
        opt_fams = [i for i in m.instruments if i.endswith("-OPTION")]
        print(
            f"  universe={m.universe_name} (id={m.risk_universe_id}) | "
            f"manager_id={m.manager_id} ({m.margin_type}) | options={opt_fams}"
        )

    if args.underlying:
        resolved = resolve_option_manager(
            universes,
            underlying=args.underlying,
            collateral=args.collateral,
            margin_type=args.margin_type,
        )
        col_info = (
            f"{resolved.collateral.name} (im_discount={resolved.collateral.im_discount}, "
            f"mm_discount={resolved.collateral.mm_discount}, addr={resolved.collateral.address})"
            if resolved.collateral
            else "n/a"
        )
        print(
            f"\nResolved manager for {args.underlying.upper()}-OPTION + {args.collateral.upper()}:\n"
            f"  universe_id={resolved.risk_universe_id} ({resolved.universe_name})\n"
            f"  manager_id={resolved.manager_id} ({resolved.margin_type})\n"
            f"  collateral={col_info}"
        )
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    client = _public_http_client(args.chain)
    universes = client.markets.get_risk_universes()
    resolved = resolve_option_manager(
        universes,
        underlying=args.underlying,
        collateral=args.collateral,
        margin_type=args.margin_type,
    )
    all_opts = client.markets.fetch_instruments(instrument_type=AssetType.option, expired=False)
    selected = filter_active_options(
        all_opts.values(),
        underlying=args.underlying,
        risk_universe_id=resolved.risk_universe_id,
        option_type=args.option_type,
        min_dte_days=args.min_dte,
        max_dte_days=args.max_dte,
        limit=args.limit,
    )

    print(
        f"\nActive {args.underlying.upper()} options in universe={resolved.universe_name} "
        f"(id={resolved.risk_universe_id}, manager_id={resolved.manager_id}, showing {len(selected)}):"
    )
    now = time.time()
    for inst in selected:
        dte = (inst.option_details.expiry - now) / 86400.0 if inst.option_details not in (None, UNSET) else 0.0
        try:
            ticker = client.markets.get_ticker(instrument_name=inst.instrument_name)
            pricing = ticker.option_pricing
            if pricing is not UNSET and pricing is not None:
                greeks = (
                    f"iv={Decimal(str(pricing.iv)):.2%} delta={Decimal(str(pricing.delta)):+.3f} "
                    f"gamma={Decimal(str(pricing.gamma)):.4f} vega={Decimal(str(pricing.vega)):.2f}"
                )
            else:
                greeks = "pricing=n/a"
            print(
                f"  {inst.instrument_name:<26} dte={dte:5.1f}d  mark=${ticker.mark_price:<10} "
                f"bid=${ticker.best_bid_price:<8} ask=${ticker.best_ask_price:<8} {greeks}"
            )
        except Exception as exc:
            print(f"  {inst.instrument_name:<26} dte={dte:5.1f}d  (ticker error: {exc})")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    dry_run = not args.live
    env_file = Path(args.env_file) if args.env_file else None
    label = f"{args.label_prefix}-quoter"

    bot_config = BotConfig(
        underlying=args.underlying.upper(),
        collateral=args.collateral.upper(),
        margin_type=args.margin_type,
        dry_run=dry_run,
        cancel_on_disconnect=not args.no_cancel_on_disconnect,
        cancel_all_on_exit=not args.no_cancel_on_exit,
        order_label_prefix=label,
        env_file=env_file,
        option_filter=OptionFilterConfig(
            underlying=args.underlying.upper(),
            option_type=args.option_type.upper(),
            min_dte_days=args.min_dte,
            max_dte_days=args.max_dte,
            max_instruments=args.max_instruments,
            instruments=tuple(args.instruments or ()),
        ),
        risk=RiskConfig(
            max_order_size=Decimal(args.max_order_size),
            max_position_per_instrument=Decimal(args.max_position),
            max_total_open_orders=args.max_open_orders,
            max_notional_per_order_usd=Decimal(args.max_notional),
            max_fee=Decimal(args.max_fee),
            min_free_margin_usd=Decimal(args.min_free_margin),
        ),
    )

    strategy = PassiveOptionQuoterStrategy(
        PassiveOptionQuoterConfig(
            order_size=Decimal(args.order_size),
            edge_bps=Decimal(args.edge_bps),
            reprice_threshold_bps=Decimal(args.reprice_bps),
            label=label,
        )
    )
    engine = OptionsBotEngine(bot_config, strategy)
    asyncio.run(engine.run(duration_sec=args.duration))
    return 0


def cmd_zero_dte(args: argparse.Namespace) -> int:
    dry_run = not args.live
    env_file = Path(args.env_file) if args.env_file else None
    log_file = Path(args.log_file) if args.log_file else None
    underlyings = tuple(u.upper() for u in args.underlyings)
    label = args.label

    bot_config = BotConfig(
        underlying=underlyings[0],
        underlyings=underlyings,
        collateral=args.collateral.upper(),
        margin_type=args.margin_type,
        dry_run=dry_run,
        cancel_on_disconnect=not args.no_cancel_on_disconnect,
        cancel_all_on_exit=not args.no_cancel_on_exit,
        order_label_prefix=label,
        env_file=env_file,
        log_file=log_file,
        option_filter=OptionFilterConfig(
            underlying=underlyings[0],
            option_type="ALL",
            min_dte_days=0.0,
            max_dte_days=args.max_dte,
            max_instruments=args.strikes_per_side * 2,
        ),
        risk=RiskConfig(
            max_order_size=Decimal(args.max_order_size),
            max_position_per_instrument=Decimal(args.max_position),
            max_total_open_orders=args.max_open_orders,
            max_notional_per_order_usd=Decimal(args.max_notional),
            max_fee=Decimal(args.max_fee),
            min_free_margin_usd=Decimal(args.min_free_margin),
            max_session_loss_usd=Decimal(args.max_session_loss),
        ),
    )

    regime_cfg = RegimeConfig(
        enabled=not args.no_regime_filter,
        rv_window_sec=args.rv_window_sec,
        sample_interval_sec=args.rv_sample_sec,
        min_samples=args.rv_min_samples,
        min_iv_rv_ratio=Decimal(args.min_iv_rv_ratio),
        allow_entries_during_warmup=args.allow_warmup_entries,
        trend_threshold_pct=Decimal(args.trend_threshold),
        skew_delta_shift=Decimal(args.skew_shift),
    )

    strategy = ZeroDTEStrangleStrategy(
        ZeroDTEStrangleConfig(
            order_size_by_underlying={
                "BTC": Decimal(args.btc_size),
                "ETH": Decimal(args.eth_size),
            },
            target_delta_min=Decimal(args.delta_min),
            target_delta_max=Decimal(args.delta_max),
            max_delta_stop=Decimal(args.delta_stop),
            min_option_price=Decimal(args.min_price),
            take_profit_decay_pct=Decimal(args.tp_decay),
            stop_loss_multiple=Decimal(args.sl_multiple),
            no_new_entries_minutes_before_expiry=args.entry_cutoff_min,
            flatten_minutes_before_expiry=args.flatten_min,
            label=label,
            regime=regime_cfg,
        )
    )
    engine = OptionsBotEngine(bot_config, strategy)
    asyncio.run(engine.run(duration_sec=args.duration))
    return 0


def cmd_backtest(args: argparse.Namespace) -> int:
    ticks = load_jsonl_ticks(Path(args.log_file))
    regime_cfg = RegimeConfig(
        enabled=not args.no_regime_filter,
        min_iv_rv_ratio=Decimal(args.min_iv_rv_ratio),
        sample_interval_sec=args.rv_sample_sec,
        min_samples=args.rv_min_samples,
    )
    strategy = ZeroDTEStrangleStrategy(
        ZeroDTEStrangleConfig(
            order_size_by_underlying={
                "BTC": Decimal(args.btc_size),
                "ETH": Decimal(args.eth_size),
            },
            target_delta_min=Decimal(args.delta_min),
            target_delta_max=Decimal(args.delta_max),
            take_profit_decay_pct=Decimal(args.tp_decay),
            stop_loss_multiple=Decimal(args.sl_multiple),
            regime=regime_cfg,
        )
    )
    engine = BacktestEngine(
        strategy,
        BacktestConfig(initial_equity_usd=Decimal(args.initial_equity)),
    )
    result = engine.run(ticks)
    win_str = f"{result.win_rate:.1%}" if result.win_rate is not None else "n/a"
    print(
        f"\nBacktest Summary ({args.log_file}):\n"
        f"  Ticks replayed:   {result.ticks_replayed}\n"
        f"  Total fills:      {len(result.fills)} (closing trades: {len(result.closing_trades)}, win rate: {win_str})\n"
        f"  Initial equity:   ${result.initial_equity_usd}\n"
        f"  Final equity:     ${result.final_equity_usd} (total PnL: ${result.total_pnl_usd:+.2f})\n"
        f"  Realized PnL:     ${result.realized_pnl_usd:+.2f}\n"
        f"  Unrealized PnL:   ${result.unrealized_pnl_usd:+.2f}\n"
        f"  Total fees:       ${result.total_fees_usd}\n"
        f"  Max drawdown:     ${result.max_drawdown_usd} ({result.max_drawdown_pct:.2%})\n"
        f"  Open positions:   {result.open_positions}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m bot",
        description="Modular Derive v3 options trading bot framework",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    # universes
    p_univ = sub.add_parser("universes", help="List Derive Risk Universes & Managers for options")
    p_univ.add_argument("--chain", default="SEPOLIA", choices=["SEPOLIA", "ETHEREUM"])
    p_univ.add_argument("--underlying", default="ETH", help="Underlying currency (e.g. ETH, BTC)")
    p_univ.add_argument("--collateral", default="USDC", help="Collateral currency (e.g. USDC)")
    p_univ.add_argument("--margin-type", default=None, help="Filter margin type (e.g. SM or PM2)")
    p_univ.set_defaults(func=cmd_universes)

    # scan
    p_scan = sub.add_parser("scan", help="Scan active option contracts with mark price, IV, and Greeks")
    p_scan.add_argument("--chain", default="SEPOLIA", choices=["SEPOLIA", "ETHEREUM"])
    p_scan.add_argument("--underlying", default="ETH")
    p_scan.add_argument("--collateral", default="USDC")
    p_scan.add_argument("--margin-type", default=None)
    p_scan.add_argument("--option-type", default="ALL", choices=["C", "P", "ALL"])
    p_scan.add_argument("--min-dte", type=float, default=1.0)
    p_scan.add_argument("--max-dte", type=float, default=30.0)
    p_scan.add_argument("--limit", type=int, default=10)
    p_scan.set_defaults(func=cmd_scan)

    # run (generic passive quoter)
    p_run = sub.add_parser("run", help="Run the passive options quoter (defaults to safe --dry-run)")
    p_run.add_argument("--underlying", default="ETH")
    p_run.add_argument("--collateral", default="USDC")
    p_run.add_argument("--margin-type", default=None)
    p_run.add_argument("--option-type", default="ALL", choices=["C", "P", "ALL"])
    p_run.add_argument("--min-dte", type=float, default=1.0)
    p_run.add_argument("--max-dte", type=float, default=30.0)
    p_run.add_argument("--max-instruments", type=int, default=2)
    p_run.add_argument("--instruments", nargs="*", help="Explicit option instrument names to trade")
    p_run.add_argument("--live", action="store_true", help="Send LIVE orders (default is dry-run)")
    p_run.add_argument("--duration", type=float, default=None, help="Optional max runtime in seconds")
    p_run.add_argument("--env-file", default=None, help="Path to .env file")
    p_run.add_argument("--label-prefix", default="optbot")
    p_run.add_argument("--order-size", default="0.1")
    p_run.add_argument("--edge-bps", default="500")
    p_run.add_argument("--reprice-bps", default="100")
    p_run.add_argument("--max-order-size", default="1")
    p_run.add_argument("--max-position", default="5")
    p_run.add_argument("--max-open-orders", type=int, default=10)
    p_run.add_argument("--max-notional", default="2500")
    p_run.add_argument("--max-fee", default="100")
    p_run.add_argument("--min-free-margin", default="100")
    p_run.add_argument("--no-cancel-on-disconnect", action="store_true")
    p_run.add_argument("--no-cancel-on-exit", action="store_true")
    p_run.set_defaults(func=cmd_run)

    # 0dte (BTC + ETH short 0DTE delta-targeted strangle)
    p_0dte = sub.add_parser(
        "0dte",
        help="Run the Short 0DTE Delta-Targeted Strangle strategy for BTC and ETH (defaults to safe --dry-run)",
    )
    p_0dte.add_argument("--underlyings", nargs="+", default=["BTC", "ETH"], help="Underlyings (default: BTC ETH)")
    p_0dte.add_argument("--collateral", default="USDC")
    p_0dte.add_argument("--margin-type", default=None)
    p_0dte.add_argument("--max-dte", type=float, default=1.0, help="Max DTE in days for nearest expiry (default: 1.0)")
    p_0dte.add_argument("--strikes-per-side", type=int, default=6, help="OTM strikes per side around spot")
    p_0dte.add_argument("--btc-size", default="0.01", help="BTC option contract size")
    p_0dte.add_argument("--eth-size", default="0.1", help="ETH option contract size")
    p_0dte.add_argument("--delta-min", default="0.10", help="Minimum |delta| to sell (default: 0.10)")
    p_0dte.add_argument("--delta-max", default="0.20", help="Maximum |delta| to sell (default: 0.20)")
    p_0dte.add_argument("--delta-stop", default="0.45", help="Emergency |delta| stop-loss (default: 0.45)")
    p_0dte.add_argument("--min-price", default="1.0", help="Minimum option mark price in USD (default: 1.0)")
    p_0dte.add_argument("--tp-decay", default="0.50", help="Take-profit decay fraction (default: 0.50 = 50%%)")
    p_0dte.add_argument("--sl-multiple", default="2.0", help="Stop-loss multiple of entry price (default: 2.0)")
    p_0dte.add_argument("--entry-cutoff-min", type=float, default=60.0, help="Stop new entries N min before expiry")
    p_0dte.add_argument("--flatten-min", type=float, default=15.0, help="Auto-flatten N min before expiry")
    # IV-vs-RV regime & asymmetric skew options
    p_0dte.add_argument("--no-regime-filter", action="store_true", help="Disable IV-vs-RV regime gating")
    p_0dte.add_argument("--min-iv-rv-ratio", default="1.20", help="Min IV/RV ratio to open shorts (default: 1.20)")
    p_0dte.add_argument("--rv-window-sec", type=float, default=7200.0, help="Rolling RV window in seconds")
    p_0dte.add_argument("--rv-sample-sec", type=float, default=15.0, help="Min seconds between RV price samples")
    p_0dte.add_argument("--rv-min-samples", type=int, default=4, help="Min samples before RV warmup completes")
    p_0dte.add_argument("--allow-warmup-entries", action="store_true", help="Allow entries before RV warmup")
    p_0dte.add_argument("--trend-threshold", default="0.01", help="Return threshold for trend skew (default: 0.01)")
    p_0dte.add_argument("--skew-shift", default="0.03", help="Delta shift applied on trend skew (default: 0.03)")
    p_0dte.add_argument("--log-file", default=None, help="Optional JSONL path to record ticks & intents")
    p_0dte.add_argument("--live", action="store_true", help="Send LIVE orders (default is dry-run)")
    p_0dte.add_argument("--duration", type=float, default=None, help="Optional max runtime in seconds")
    p_0dte.add_argument("--env-file", default=None, help="Path to .env file")
    p_0dte.add_argument("--label", default="optbot-0dte")
    p_0dte.add_argument("--max-order-size", default="1")
    p_0dte.add_argument("--max-position", default="2")
    p_0dte.add_argument("--max-open-orders", type=int, default=12)
    p_0dte.add_argument("--max-notional", default="2500")
    p_0dte.add_argument("--max-fee", default="100")
    p_0dte.add_argument("--min-free-margin", default="100")
    p_0dte.add_argument("--max-session-loss", default="500", help="Daily/session loss circuit breaker in USD")
    p_0dte.add_argument("--no-cancel-on-disconnect", action="store_true")
    p_0dte.add_argument("--no-cancel-on-exit", action="store_true")
    p_0dte.set_defaults(func=cmd_zero_dte)

    # backtest (replay recorded JSONL ticks)
    p_bt = sub.add_parser("backtest", help="Replay recorded Derive JSONL ticks through ZeroDTEStrangleStrategy")
    p_bt.add_argument("--log-file", required=True, help="Path to JSONL file recorded with `bot 0dte --log-file`")
    p_bt.add_argument("--initial-equity", default="10000", help="Starting equity in USD (default: 10000)")
    p_bt.add_argument("--btc-size", default="0.01")
    p_bt.add_argument("--eth-size", default="0.1")
    p_bt.add_argument("--delta-min", default="0.10")
    p_bt.add_argument("--delta-max", default="0.20")
    p_bt.add_argument("--tp-decay", default="0.50")
    p_bt.add_argument("--sl-multiple", default="2.0")
    p_bt.add_argument("--no-regime-filter", action="store_true")
    p_bt.add_argument("--min-iv-rv-ratio", default="1.20")
    p_bt.add_argument("--rv-sample-sec", type=float, default=15.0)
    p_bt.add_argument("--rv-min-samples", type=int, default=4)
    p_bt.set_defaults(func=cmd_backtest)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _setup_logging(verbose=args.verbose)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
