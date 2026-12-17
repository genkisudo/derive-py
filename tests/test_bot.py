"""Unit tests for the modular Derive v3 options trading bot (`bot/`)."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest

from bot.config import RiskConfig
from bot.risk import RiskGuard, quantize_step
from bot.strategy import MarketSnapshot, PassiveOptionQuoterConfig, PassiveOptionQuoterStrategy
from bot.universe import (
    RiskUniverseError,
    filter_active_options,
    resolve_option_manager,
    validate_subaccount_for_options,
)
from derive_py.data_types.generated_models import AssetType, Direction, OrderType, TimeInForce


def _make_collateral(name: str, im_discount: str = "1", mm_discount: str = "1", address: str = "0xabc"):
    return SimpleNamespace(
        name=name,
        address=address,
        im_discount=im_discount,
        mm_discount=mm_discount,
        min_deposit_usd="1",
        erc20=None,
    )


def _make_universes():
    fallback = SimpleNamespace(
        risk_universe_id=0,
        name="FALLBACK",
        managers=[
            SimpleNamespace(
                manager_id=0,
                margin_type="SM",
                instruments=[],
                collaterals=[_make_collateral("USDC", im_discount="0")],
            )
        ],
    )
    prime = SimpleNamespace(
        risk_universe_id=1,
        name="PRIME",
        managers=[
            SimpleNamespace(
                manager_id=3,
                margin_type="SM",
                instruments=["BTC-OPTION", "BTC-PERP", "ETH-OPTION", "ETH-PERP"],
                collaterals=[
                    _make_collateral("USDC", im_discount="1", mm_discount="1"),
                    _make_collateral("ZERO", im_discount="0", mm_discount="0"),
                ],
            ),
            SimpleNamespace(
                manager_id=12,
                margin_type="PM2",
                instruments=["ETH-OPTION", "ETH-PERP"],
                collaterals=[_make_collateral("USDC", im_discount="1", mm_discount="1")],
            ),
        ],
    )
    return [fallback, prime]


def _make_option(
    name: str,
    *,
    underlying: str = "ETH",
    option_type: str = "C",
    expiry: int = 1_800_000_000,
    strike: str = "3000",
    risk_universe_id: int = 1,
    is_active: bool = True,
    tick_size: str = "0.5",
    amount_step: str = "0.1",
    minimum_amount: str = "0.1",
    maximum_amount: str = "100",
):
    return SimpleNamespace(
        instrument_name=name,
        instrument_type=AssetType.option,
        base_currency=underlying,
        risk_universe_id=risk_universe_id,
        is_active=is_active,
        tick_size=tick_size,
        amount_step=amount_step,
        minimum_amount=minimum_amount,
        maximum_amount=maximum_amount,
        option_details=SimpleNamespace(
            expiry=expiry,
            option_type=option_type,
            strike=strike,
        ),
    )


def test_resolve_option_manager_skips_fallback_and_checks_im_discount():
    universes = _make_universes()

    resolved_sm = resolve_option_manager(universes, underlying="ETH", collateral="USDC", margin_type="SM")
    assert resolved_sm.risk_universe_id == 1
    assert resolved_sm.manager_id == 3
    assert resolved_sm.margin_type == "SM"

    resolved_pm2 = resolve_option_manager(universes, underlying="ETH", collateral="USDC", margin_type="PM2")
    assert resolved_pm2.manager_id == 12
    assert resolved_pm2.margin_type == "PM2"

    # Collateral with im_discount == 0 should be rejected when margin credit is required
    with pytest.raises(RiskUniverseError):
        resolve_option_manager(universes, underlying="ETH", collateral="ZERO")


def test_validate_subaccount_rejects_fallback_and_unsupported_family():
    universes = _make_universes()

    fallback_sub = SimpleNamespace(subaccount_id=1, risk_universe_id=0, manager_id=0)
    with pytest.raises(RiskUniverseError, match="fallback universe 0"):
        validate_subaccount_for_options(fallback_sub, universes, underlying="ETH")

    pm2_sub = SimpleNamespace(subaccount_id=2, risk_universe_id=1, manager_id=12)
    # Manager 12 supports ETH-OPTION, not BTC-OPTION
    with pytest.raises(RiskUniverseError, match="BTC-OPTION"):
        validate_subaccount_for_options(pm2_sub, universes, underlying="BTC")

    ok = validate_subaccount_for_options(pm2_sub, universes, underlying="ETH")
    assert ok.manager_id == 12


def test_filter_active_options_by_dte_side_and_universe():
    now = 1_700_000_000.0
    day = 86400
    opts = [
        _make_option("ETH-CALL-5D", option_type="C", expiry=int(now + 5 * day), strike="3000"),
        _make_option("ETH-PUT-5D", option_type="P", expiry=int(now + 5 * day), strike="2800"),
        _make_option("ETH-CALL-40D", option_type="C", expiry=int(now + 40 * day), strike="3200"),
        _make_option("ETH-INACTIVE", option_type="C", expiry=int(now + 5 * day), is_active=False),
        _make_option("ETH-OTHER-UNIV", option_type="C", expiry=int(now + 5 * day), risk_universe_id=2),
    ]

    filtered = filter_active_options(
        opts,
        underlying="ETH",
        risk_universe_id=1,
        option_type="C",
        min_dte_days=1.0,
        max_dte_days=30.0,
        now_sec=now,
    )
    assert [i.instrument_name for i in filtered] == ["ETH-CALL-5D"]


def test_risk_guard_quantization_and_limits():
    guard = RiskGuard(
        RiskConfig(
            max_order_size=Decimal("2"),
            max_position_per_instrument=Decimal("3"),
            max_total_open_orders=2,
            max_notional_per_order_usd=Decimal("500"),
            min_free_margin_usd=Decimal("100"),
        )
    )
    inst = _make_option("ETH-20261225-3000-C", tick_size="0.5", amount_step="0.1", minimum_amount="0.1")

    assert quantize_step(Decimal("0.37"), Decimal("0.1")) == Decimal("0.3")

    # Allowed + quantized
    ok = guard.check_order(
        instrument=inst,
        direction=Direction.buy,
        amount=Decimal("0.55"),
        limit_price=Decimal("120.3"),
        reduce_only=False,
        current_position_amount=Decimal("0"),
        open_orders=[],
        free_margin_usd=Decimal("500"),
    )
    assert ok.allowed
    assert ok.quantized_amount == Decimal("0.5")
    assert ok.quantized_price == Decimal("120.5")

    # Blocked by notional
    too_big = guard.check_order(
        instrument=inst,
        direction=Direction.buy,
        amount=Decimal("2"),
        limit_price=Decimal("300"),
        reduce_only=False,
        current_position_amount=Decimal("0"),
        open_orders=[],
        free_margin_usd=Decimal("500"),
    )
    assert not too_big.allowed
    assert "notional" in too_big.reason.lower()

    # Blocked by low free margin for risk-increasing order, allowed for reducing order
    low_margin_open = guard.check_order(
        instrument=inst,
        direction=Direction.buy,
        amount=Decimal("0.5"),
        limit_price=Decimal("100"),
        reduce_only=False,
        current_position_amount=Decimal("1"),
        open_orders=[],
        free_margin_usd=Decimal("50"),
    )
    assert not low_margin_open.allowed

    low_margin_reduce = guard.check_order(
        instrument=inst,
        direction=Direction.sell,
        amount=Decimal("0.5"),
        limit_price=Decimal("100"),
        reduce_only=True,
        current_position_amount=Decimal("1"),
        open_orders=[],
        free_margin_usd=Decimal("50"),
    )
    assert low_margin_reduce.allowed


def test_passive_option_quoter_places_and_skips_within_reprice_band():
    inst = _make_option("ETH-20261225-3000-C")
    strategy = PassiveOptionQuoterStrategy(
        PassiveOptionQuoterConfig(
            order_size=Decimal("0.2"),
            edge_bps=Decimal("500"),  # +/- 5%
            reprice_threshold_bps=Decimal("100"),
            label="optbot-quoter",
        )
    )
    ticker = SimpleNamespace(mark_price="100")

    snap_empty = MarketSnapshot(
        instrument=inst,
        ticker=ticker,
        orderbook=None,
        position_amount=Decimal("0"),
        open_orders=(),
        timestamp_ms=1,
    )
    intents = strategy.on_tick(snap_empty)
    assert len(intents) == 2
    assert {i.direction for i in intents} == {Direction.buy, Direction.sell}
    bid_intent = next(i for i in intents if i.direction == Direction.buy)
    ask_intent = next(i for i in intents if i.direction == Direction.sell)
    assert bid_intent.limit_price == Decimal("95")
    assert ask_intent.limit_price == Decimal("105")
    assert bid_intent.time_in_force == TimeInForce.post_only
    assert bid_intent.order_type == OrderType.limit

    # With resting quotes already at target, strategy should emit no churn
    existing = (
        SimpleNamespace(
            order_id="b1",
            instrument_name=inst.instrument_name,
            direction=Direction.buy,
            limit_price="95",
            label="optbot-quoter",
        ),
        SimpleNamespace(
            order_id="a1",
            instrument_name=inst.instrument_name,
            direction=Direction.sell,
            limit_price="105",
            label="optbot-quoter",
        ),
    )
    snap_resting = MarketSnapshot(
        instrument=inst,
        ticker=ticker,
        orderbook=None,
        position_amount=Decimal("0"),
        open_orders=existing,
        timestamp_ms=2,
    )
    assert strategy.on_tick(snap_resting) == []
