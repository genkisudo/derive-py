"""Unit tests for the IV-vs-RV Volatility Regime Filter, Asymmetric Skew, and JSONL logging."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from bot.config import BotConfig
from bot.engine import OptionsBotEngine
from bot.regime import RegimeConfig, VolatilityRegimeTracker
from bot.strategy import MarketSnapshot
from bot.zero_dte import ZeroDTEStrangleConfig, ZeroDTEStrangleStrategy
from derive_py.data_types.generated_models import AssetType, Direction


def _make_opt(name: str, *, underlying: str = "ETH", option_type: str = "C", expiry: int = 1_700_020_000):
    return SimpleNamespace(
        instrument_name=name,
        instrument_type=AssetType.option,
        base_currency=underlying,
        risk_universe_id=1,
        is_active=True,
        tick_size="0.5",
        amount_step="0.01",
        minimum_amount="0.1",
        maximum_amount="100",
        option_details=SimpleNamespace(expiry=expiry, option_type=option_type, strike="3200"),
    )


def _make_ticker(mark: str, delta: str, iv: str, index_price: str):
    return SimpleNamespace(
        index_price=index_price,
        mark_price=mark,
        best_bid_price=mark,
        best_ask_price=mark,
        option_pricing=SimpleNamespace(delta=delta, iv=iv),
    )


def test_regime_warmup_blocks_entries_until_min_samples():
    tracker = VolatilityRegimeTracker(
        RegimeConfig(sample_interval_sec=10.0, min_samples=4, allow_entries_during_warmup=False)
    )
    tracker.record_price("ETH", 1000.0, Decimal("3000"))
    tracker.record_price("ETH", 1010.0, Decimal("3001"))

    decision = tracker.evaluate(
        underlying="ETH",
        implied_vol=Decimal("0.80"),
        base_delta_min=Decimal("0.10"),
        base_delta_max=Decimal("0.20"),
    )
    assert not decision.is_warmed_up
    assert not decision.allow_new_entries


def test_regime_allows_calm_vrp_and_blocks_high_rv_breakout():
    tracker = VolatilityRegimeTracker(
        RegimeConfig(sample_interval_sec=60.0, min_samples=4, min_iv_rv_ratio=Decimal("1.20"))
    )

    # Calm ETH: tiny 0.02% moves every 60s -> low annualized RV (~15%) vs IV=80%
    t = 1_700_000_000.0
    for idx, price in enumerate(["3000.0", "3000.5", "3000.2", "3000.6", "3000.3"]):
        tracker.record_price("ETH", t + idx * 60.0, Decimal(price))

    calm = tracker.evaluate(
        underlying="ETH",
        implied_vol=Decimal("0.80"),
        base_delta_min=Decimal("0.10"),
        base_delta_max=Decimal("0.20"),
    )
    assert calm.is_warmed_up
    assert calm.allow_new_entries
    assert calm.iv_rv_ratio is not None and calm.iv_rv_ratio >= Decimal("1.20")

    # High-RV BTC breakout: 0.5% swings every 60s -> huge annualized RV (>300%) vs IV=80%
    for idx, price in enumerate(["90000", "90500", "89900", "90600", "89800"]):
        tracker.record_price("BTC", t + idx * 60.0, Decimal(price))

    breakout = tracker.evaluate(
        underlying="BTC",
        implied_vol=Decimal("0.80"),
        base_delta_min=Decimal("0.10"),
        base_delta_max=Decimal("0.20"),
    )
    assert breakout.is_warmed_up
    assert not breakout.allow_new_entries
    assert "high-RV" in breakout.reason


def test_asymmetric_delta_skew_in_uptrend_and_downtrend():
    cfg = RegimeConfig(
        sample_interval_sec=60.0,
        min_samples=4,
        min_iv_rv_ratio=Decimal("0.10"),
        trend_threshold_pct=Decimal("0.01"),  # 1%
        skew_delta_shift=Decimal("0.03"),
    )
    tracker = VolatilityRegimeTracker(cfg)
    t = 1_700_000_000.0

    # Uptrend (+2%): calls pushed further OTM [0.07, 0.17], puts shifted to [0.13, 0.23]
    for idx, p in enumerate(["3000", "3015", "3030", "3045", "3060"]):
        tracker.record_price("ETH", t + idx * 60.0, Decimal(p))
    up = tracker.evaluate(
        underlying="ETH",
        implied_vol=Decimal("0.90"),
        base_delta_min=Decimal("0.10"),
        base_delta_max=Decimal("0.20"),
    )
    assert up.trend == "UP"
    assert up.call_delta_range == (Decimal("0.07"), Decimal("0.17"))
    assert up.put_delta_range == (Decimal("0.13"), Decimal("0.23"))

    # Downtrend (-2%): calls shifted to [0.13, 0.23], puts pushed further OTM [0.07, 0.17]
    for idx, p in enumerate(["90000", "89550", "89100", "88650", "88200"]):
        tracker.record_price("BTC", t + idx * 60.0, Decimal(p))
    down = tracker.evaluate(
        underlying="BTC",
        implied_vol=Decimal("0.90"),
        base_delta_min=Decimal("0.10"),
        base_delta_max=Decimal("0.20"),
    )
    assert down.trend == "DOWN"
    assert down.call_delta_range == (Decimal("0.13"), Decimal("0.23"))
    assert down.put_delta_range == (Decimal("0.07"), Decimal("0.17"))


def test_zero_dte_strategy_cancels_resting_entry_on_high_rv_regime():
    now = 1_700_000_000
    expiry = now + 3 * 3600
    strat = ZeroDTEStrangleStrategy(
        ZeroDTEStrangleConfig(
            regime=RegimeConfig(sample_interval_sec=60.0, min_samples=4, min_iv_rv_ratio=Decimal("1.20"))
        )
    )
    opt = _make_opt("ETH-20261218-3200-C", expiry=expiry)

    # Feed high-RV breakout prices
    for idx, p in enumerate(["3000", "3030", "2990", "3040", "2980"]):
        strat.regime_tracker.record_price("ETH", now - 300 + idx * 60, Decimal(p))

    resting = SimpleNamespace(
        order_id="sell-1",
        instrument_name=opt.instrument_name,
        direction=Direction.sell,
        limit_price="20.0",
        label="optbot-0dte",
    )
    intents = strat.on_tick(
        MarketSnapshot(
            instrument=opt,
            ticker=_make_ticker("20.0", "0.15", iv="0.70", index_price="2980"),
            orderbook=None,
            position_amount=Decimal("0"),
            open_orders=(resting,),
            timestamp_ms=now * 1000,
        )
    )
    assert len(intents) == 1
    assert intents[0].action == "cancel"
    assert intents[0].order_id == "sell-1"
    assert "regime block" in intents[0].reason


def test_engine_writes_jsonl_tick_log(tmp_path: Path):
    log_path = tmp_path / "ticks.jsonl"
    strat = ZeroDTEStrangleStrategy(ZeroDTEStrangleConfig(regime=RegimeConfig(enabled=False)))
    engine = OptionsBotEngine(BotConfig(log_file=log_path), strat)

    opt = _make_opt("ETH-20261218-3200-C")
    snap = MarketSnapshot(
        instrument=opt,
        ticker=_make_ticker("20.0", "0.15", iv="0.80", index_price="3000"),
        orderbook=None,
        position_amount=Decimal("0"),
        open_orders=(),
        timestamp_ms=1_700_000_000_000,
    )
    intents = strat.on_tick(snap)
    engine._write_jsonl_record(snap, intents)

    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    row = json.loads(lines[0])
    assert row["instrument"] == "ETH-20261218-3200-C"
    assert row["iv"] == "0.80"
    assert row["delta"] == "0.15"
    assert len(row["intents"]) == 1
    assert row["intents"][0]["action"] == "place"
