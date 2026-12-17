"""Unit tests for the event-driven JSONL replay backtester (`bot/backtest.py`)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from bot.backtest import BacktestConfig, BacktestEngine, load_jsonl_ticks, parse_option_instrument
from bot.regime import RegimeConfig
from bot.zero_dte import ZeroDTEStrangleConfig, ZeroDTEStrangleStrategy


def _ts_ms(year: int, month: int, day: int, hour: int, minute: int = 0) -> int:
    return int(datetime(year, month, day, hour, minute, tzinfo=timezone.utc).timestamp() * 1000)


def test_parse_option_instrument():
    inst = parse_option_instrument("BTC-20261218-47000-C")
    assert inst is not None
    assert inst.base_currency == "BTC"
    assert inst.option_details.option_type == "C"
    assert inst.option_details.strike == "47000"
    assert parse_option_instrument("ETH-PERP") is None


def test_backtest_short_0dte_take_profit_trade(tmp_path: Path):
    # 08:00 UTC expiry on 2026-12-18; ticks at 04:00 -> 04:05 -> 05:00 -> 05:05
    log_path = tmp_path / "tp_session.jsonl"
    ticks = [
        # 1. Strategy sees ETH call at 0.15 delta, mark=$20, places passive sell @ ~$20.1
        {
            "ts_ms": _ts_ms(2026, 12, 18, 4, 0),
            "instrument": "ETH-20261218-3200-C",
            "underlying": "ETH",
            "index_price": "3000",
            "mark_price": "20.0",
            "best_bid": "19.5",
            "best_ask": "20.5",
            "iv": "0.80",
            "delta": "0.15",
        },
        # 2. Market bid ticks up to $20.2 -> fills resting passive sell @ $20.1!
        {
            "ts_ms": _ts_ms(2026, 12, 18, 4, 5),
            "instrument": "ETH-20261218-3200-C",
            "underlying": "ETH",
            "index_price": "3005",
            "mark_price": "20.2",
            "best_bid": "20.2",
            "best_ask": "20.6",
            "iv": "0.80",
            "delta": "0.15",
        },
        # 3. Option decays >50% to mark=$9.0 -> strategy places passive reduce_only TP buy @ $9.0
        {
            "ts_ms": _ts_ms(2026, 12, 18, 5, 0),
            "instrument": "ETH-20261218-3200-C",
            "underlying": "ETH",
            "index_price": "2990",
            "mark_price": "9.0",
            "best_bid": "8.8",
            "best_ask": "9.2",
            "iv": "0.75",
            "delta": "0.06",
        },
        # 4. Ask drops to $8.9 -> fills resting TP buy @ $9.0!
        {
            "ts_ms": _ts_ms(2026, 12, 18, 5, 5),
            "instrument": "ETH-20261218-3200-C",
            "underlying": "ETH",
            "index_price": "2985",
            "mark_price": "8.8",
            "best_bid": "8.6",
            "best_ask": "8.9",
            "iv": "0.75",
            "delta": "0.05",
        },
    ]
    log_path.write_text("\n".join(json.dumps(t) for t in ticks) + "\n", encoding="utf-8")

    strategy = ZeroDTEStrangleStrategy(
        ZeroDTEStrangleConfig(
            order_size_by_underlying={"ETH": Decimal("1.0")},
            regime=RegimeConfig(enabled=False),
        )
    )
    bt = BacktestEngine(strategy, BacktestConfig(initial_equity_usd=Decimal("10000")))
    res = bt.run(load_jsonl_ticks(log_path))

    assert res.ticks_replayed == 4
    assert len(res.fills) == 2
    assert res.realized_pnl_usd > Decimal("10")  # Sold ~$20.1, bought back ~$9.0 -> +$11.1 profit
    assert res.final_equity_usd > Decimal("10000")
    assert res.win_rate == Decimal("1.0000")
    assert res.open_positions == {}


def test_backtest_short_0dte_stop_loss_ioc_exit():
    ticks = [
        {
            "ts_ms": _ts_ms(2026, 12, 18, 4, 0),
            "instrument": "ETH-20261218-3200-C",
            "underlying": "ETH",
            "index_price": "3000",
            "mark_price": "20.0",
            "best_bid": "19.5",
            "best_ask": "20.5",
            "iv": "0.80",
            "delta": "0.15",
        },
        # Fill entry sell
        {
            "ts_ms": _ts_ms(2026, 12, 18, 4, 5),
            "instrument": "ETH-20261218-3200-C",
            "underlying": "ETH",
            "index_price": "3005",
            "mark_price": "20.2",
            "best_bid": "20.2",
            "best_ask": "20.6",
            "iv": "0.80",
            "delta": "0.15",
        },
        # Price spikes >2x to $45 -> triggers aggressive IOC stop-loss buy immediately!
        {
            "ts_ms": _ts_ms(2026, 12, 18, 4, 20),
            "instrument": "ETH-20261218-3200-C",
            "underlying": "ETH",
            "index_price": "3150",
            "mark_price": "45.0",
            "best_bid": "44.0",
            "best_ask": "46.0",
            "iv": "0.95",
            "delta": "0.42",
        },
    ]
    strategy = ZeroDTEStrangleStrategy(
        ZeroDTEStrangleConfig(
            order_size_by_underlying={"ETH": Decimal("1.0")},
            regime=RegimeConfig(enabled=False),
        )
    )
    bt = BacktestEngine(strategy, BacktestConfig(initial_equity_usd=Decimal("10000")))
    res = bt.run(ticks)

    assert len(res.fills) == 2
    assert res.fills[1].is_taker is True
    assert res.realized_pnl_usd < Decimal("0")
    assert res.max_drawdown_usd > Decimal("0")
    assert res.open_positions == {}
