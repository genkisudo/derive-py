"""Unit tests for the Short 0DTE Delta-Targeted Strangle strategy (BTC & ETH)."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

from bot.regime import RegimeConfig
from bot.strategy import MarketSnapshot
from bot.universe import resolve_option_manager_for_underlyings, select_nearest_expiry_otm_options
from bot.zero_dte import ZeroDTEStrangleConfig, ZeroDTEStrangleStrategy
from derive_py.data_types.generated_models import AssetType, Direction, TimeInForce


def _make_opt(
    name: str,
    *,
    underlying: str = "ETH",
    option_type: str = "C",
    expiry: int = 1_700_010_800,  # 3 hours after now=1_700_000_000
    strike: str = "3200",
    tick_size: str = "0.5",
    minimum_amount: str = "0.1",
):
    return SimpleNamespace(
        instrument_name=name,
        instrument_type=AssetType.option,
        base_currency=underlying,
        risk_universe_id=1,
        is_active=True,
        tick_size=tick_size,
        amount_step="0.01",
        minimum_amount=minimum_amount,
        maximum_amount="100",
        option_details=SimpleNamespace(expiry=expiry, option_type=option_type, strike=strike),
    )


def _make_ticker(mark: str, delta: str, *, bid: str = "0", ask: str = "0"):
    return SimpleNamespace(
        mark_price=mark,
        best_bid_price=bid,
        best_ask_price=ask,
        option_pricing=SimpleNamespace(delta=delta),
    )


def test_zero_dte_entries_for_btc_and_eth_in_delta_band():
    now = 1_700_000_000
    expiry = now + 3 * 3600  # 180 min left (> 60m cutoff)
    strat = ZeroDTEStrangleStrategy(ZeroDTEStrangleConfig(regime=RegimeConfig(enabled=False)))

    eth_call = _make_opt("ETH-20261218-3200-C", underlying="ETH", option_type="C", expiry=expiry, minimum_amount="0.1")
    eth_call_2 = _make_opt(
        "ETH-20261218-3250-C", underlying="ETH", option_type="C", expiry=expiry, minimum_amount="0.1"
    )
    btc_put = _make_opt("BTC-20261218-85000-P", underlying="BTC", option_type="P", expiry=expiry, minimum_amount="0.01")

    # 1. ETH call at 0.15 delta -> places passive post_only SELL
    intents = strat.on_tick(
        MarketSnapshot(
            instrument=eth_call,
            ticker=_make_ticker("20.0", "0.15", bid="19.5", ask="20.5"),
            orderbook=None,
            position_amount=Decimal("0"),
            open_orders=(),
            timestamp_ms=now * 1000,
        )
    )
    assert len(intents) == 1
    assert intents[0].action == "place"
    assert intents[0].direction == Direction.sell
    assert intents[0].time_in_force == TimeInForce.post_only
    assert intents[0].amount == Decimal("0.1")

    # 2. Second ETH call strike in delta band should NOT double-up the same (ETH, C) leg
    intents_dup = strat.on_tick(
        MarketSnapshot(
            instrument=eth_call_2,
            ticker=_make_ticker("15.0", "0.12", bid="14.5", ask="15.5"),
            orderbook=None,
            position_amount=Decimal("0"),
            open_orders=(),
            timestamp_ms=now * 1000,
        )
    )
    assert intents_dup == []

    # 3. BTC put at -0.16 delta -> places passive post_only SELL with BTC size 0.01
    intents_btc = strat.on_tick(
        MarketSnapshot(
            instrument=btc_put,
            ticker=_make_ticker("120.0", "-0.16", bid="118.0", ask="122.0"),
            orderbook=None,
            position_amount=Decimal("0"),
            open_orders=(),
            timestamp_ms=now * 1000,
        )
    )
    assert len(intents_btc) == 1
    assert intents_btc[0].direction == Direction.sell
    assert intents_btc[0].amount == Decimal("0.01")
    assert intents_btc[0].time_in_force == TimeInForce.post_only


def test_zero_dte_take_profit_50pct_decay():
    now = 1_700_000_000
    expiry = now + 2 * 3600
    strat = ZeroDTEStrangleStrategy(ZeroDTEStrangleConfig())
    eth_call = _make_opt("ETH-20261218-3200-C", expiry=expiry)

    # Short -0.1 from entry $20.0, now decayed to $9.5 (<= 50% of $20)
    intents = strat.on_tick(
        MarketSnapshot(
            instrument=eth_call,
            ticker=_make_ticker("9.5", "0.06", bid="9.0", ask="10.0"),
            orderbook=None,
            position_amount=Decimal("-0.1"),
            position_avg_price=Decimal("20.0"),
            open_orders=(),
            timestamp_ms=now * 1000,
        )
    )
    assert len(intents) == 1
    tp = intents[0]
    assert tp.action == "place"
    assert tp.direction == Direction.buy
    assert tp.reduce_only is True
    assert tp.time_in_force == TimeInForce.post_only
    assert tp.amount == Decimal("0.1")


def test_zero_dte_stop_loss_2x_entry_uses_aggressive_ioc():
    now = 1_700_000_000
    expiry = now + 2 * 3600
    strat = ZeroDTEStrangleStrategy(ZeroDTEStrangleConfig())
    eth_call = _make_opt("ETH-20261218-3200-C", expiry=expiry)

    # Short -0.1 from entry $20.0, mark spiked to $41.0 (>= 2.0x)
    intents = strat.on_tick(
        MarketSnapshot(
            instrument=eth_call,
            ticker=_make_ticker("41.0", "0.35", bid="40.0", ask="42.0"),
            orderbook=None,
            position_amount=Decimal("-0.1"),
            position_avg_price=Decimal("20.0"),
            open_orders=(),
            timestamp_ms=now * 1000,
        )
    )
    assert len(intents) == 1
    sl = intents[0]
    assert sl.action == "place"
    assert sl.direction == Direction.buy
    assert sl.reduce_only is True
    assert sl.time_in_force == TimeInForce.ioc
    assert sl.limit_price > Decimal("42.0")


def test_zero_dte_entry_cutoff_60m_and_auto_flatten_15m():
    now = 1_700_000_000
    strat = ZeroDTEStrangleStrategy(ZeroDTEStrangleConfig())

    # 45 minutes to expiry -> cancels resting entry, no new entries
    eth_45m = _make_opt("ETH-20261218-3200-C", expiry=now + 45 * 60)
    resting_entry = SimpleNamespace(
        order_id="e1",
        instrument_name=eth_45m.instrument_name,
        direction=Direction.sell,
        limit_price="20.0",
        label="optbot-0dte",
    )
    intents_cutoff = strat.on_tick(
        MarketSnapshot(
            instrument=eth_45m,
            ticker=_make_ticker("20.0", "0.15"),
            orderbook=None,
            position_amount=Decimal("0"),
            open_orders=(resting_entry,),
            timestamp_ms=now * 1000,
        )
    )
    assert len(intents_cutoff) == 1
    assert intents_cutoff[0].action == "cancel"
    assert intents_cutoff[0].order_id == "e1"

    # 10 minutes to expiry with open short -> aggressive IOC reduce_only flatten
    eth_10m = _make_opt("ETH-20261218-3200-C", expiry=now + 10 * 60)
    intents_flatten = strat.on_tick(
        MarketSnapshot(
            instrument=eth_10m,
            ticker=_make_ticker("12.0", "0.10", bid="11.5", ask="12.5"),
            orderbook=None,
            position_amount=Decimal("-0.1"),
            position_avg_price=Decimal("20.0"),
            open_orders=(),
            timestamp_ms=now * 1000,
        )
    )
    assert len(intents_flatten) == 1
    flat = intents_flatten[0]
    assert flat.action == "place"
    assert flat.direction == Direction.buy
    assert flat.reduce_only is True
    assert flat.time_in_force == TimeInForce.ioc


def test_multi_underlying_manager_and_nearest_expiry_otm_selector():
    universes = [
        SimpleNamespace(
            risk_universe_id=1,
            name="PRIME",
            managers=[
                SimpleNamespace(
                    manager_id=1,
                    margin_type="SM",
                    instruments=["BTC-OPTION", "ETH-OPTION"],
                    collaterals=[SimpleNamespace(name="USDC", im_discount="1", mm_discount="1", address="0x1")],
                )
            ],
        )
    ]
    resolved = resolve_option_manager_for_underlyings(universes, underlyings=["BTC", "ETH"], collateral="USDC")
    assert resolved.manager_id == 1

    now = 1_700_000_000.0
    near_exp = int(now + 6 * 3600)
    far_exp = int(now + 18 * 3600)
    chain = [
        _make_opt("ETH-NEAR-2900-P", option_type="P", expiry=near_exp, strike="2900"),
        _make_opt("ETH-NEAR-2800-P", option_type="P", expiry=near_exp, strike="2800"),
        _make_opt("ETH-NEAR-3100-C", option_type="C", expiry=near_exp, strike="3100"),
        _make_opt("ETH-NEAR-3200-C", option_type="C", expiry=near_exp, strike="3200"),
        _make_opt("ETH-FAR-3100-C", option_type="C", expiry=far_exp, strike="3100"),
    ]
    picked = select_nearest_expiry_otm_options(
        chain,
        underlying="ETH",
        spot_price=Decimal("3000"),
        risk_universe_id=1,
        strikes_per_side=1,
        now_sec=now,
    )
    assert {i.instrument_name for i in picked} == {"ETH-NEAR-3100-C", "ETH-NEAR-2900-P"}
