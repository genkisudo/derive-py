"""Integration tests for OptionsBotEngine circuit breaker, error backoff, and private fill resync."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot.config import BotConfig, RiskConfig
from bot.engine import OptionsBotEngine
from bot.strategy import MarketSnapshot, OptionStrategy, OrderIntent
from derive_py.data_types.generated_models import AssetType, Direction, OrderType, TimeInForce


class _StubStrategy(OptionStrategy):
    def __init__(self, intents: list[OrderIntent]):
        self._intents = intents

    def on_tick(self, snapshot: MarketSnapshot) -> list[OrderIntent]:
        return list(self._intents)


def _make_inst(name: str = "ETH-20261218-1525-C"):
    return SimpleNamespace(
        instrument_name=name,
        instrument_type=AssetType.option,
        base_currency="ETH",
        risk_universe_id=1,
        is_active=True,
        tick_size="0.1",
        amount_step="0.1",
        minimum_amount="0.1",
        maximum_amount="100",
        option_details=SimpleNamespace(expiry=1_800_000_000, option_type="C", strike="1525"),
    )


def _make_mock_client(subaccount_value: str = "10000", initial_margin: str = "1000"):
    sub_state = SimpleNamespace(
        subaccount_id=86285,
        subaccount_value=subaccount_value,
        initial_margin=initial_margin,
        is_under_liquidation=False,
    )
    orders = SimpleNamespace(
        list_open=AsyncMock(return_value=[]),
        create=AsyncMock(
            return_value=SimpleNamespace(
                order=SimpleNamespace(
                    order_id="ord-1",
                    order_status="open",
                    amount="0.1",
                    limit_price="2.5",
                )
            )
        ),
        cancel=AsyncMock(),
        cancel_by_label=AsyncMock(return_value=SimpleNamespace(cancelled_orders=1)),
    )
    positions = SimpleNamespace(list=AsyncMock(return_value=[]))
    sub = SimpleNamespace(
        id=86285,
        state=sub_state,
        refresh=AsyncMock(),
        orders=orders,
        positions=positions,
    )
    return SimpleNamespace(active_subaccount=sub)


@pytest.mark.asyncio
async def test_circuit_breaker_trips_cancels_orders_and_allows_only_reduce_only():
    cfg = BotConfig(
        dry_run=False,
        risk=RiskConfig(max_session_loss_usd=Decimal("200")),
    )
    engine = OptionsBotEngine(cfg, _StubStrategy([]))
    engine._has_subaccount = True
    inst = _make_inst()
    engine._instruments = {inst.instrument_name: inst}  # type: ignore[assignment]

    client = _make_mock_client(subaccount_value="10000")

    # Initial sync sets session start value = $10,000
    await engine._resync_account_state(client)  # type: ignore[arg-type]
    assert not engine._circuit_breaker_tripped
    assert engine._session_start_value == Decimal("10000")

    # Drawdown of -$250 breaches max_session_loss_usd=$200 -> trips breaker & cancels bot orders
    client.active_subaccount.state.subaccount_value = "9750"
    await engine._resync_account_state(client)  # type: ignore[arg-type]
    assert engine._circuit_breaker_tripped
    client.active_subaccount.orders.cancel_by_label.assert_awaited_once_with(label=cfg.order_label_prefix)

    # Non-reducing order is blocked
    await engine._execute_intent(
        client,  # type: ignore[arg-type]
        OrderIntent(
            action="place",
            instrument_name=inst.instrument_name,
            direction=Direction.sell,
            amount=Decimal("0.1"),
            limit_price=Decimal("2.5"),
            order_type=OrderType.limit,
            time_in_force=TimeInForce.post_only,
            reduce_only=False,
        ),
    )
    assert engine.intents_rejected == 1
    assert engine.intents_executed == 0

    # Reduce-only exit order IS still allowed so positions can be closed safely
    await engine._execute_intent(
        client,  # type: ignore[arg-type]
        OrderIntent(
            action="place",
            instrument_name=inst.instrument_name,
            direction=Direction.buy,
            amount=Decimal("0.1"),
            limit_price=Decimal("2.5"),
            order_type=OrderType.limit,
            time_in_force=TimeInForce.ioc,
            reduce_only=True,
        ),
    )
    assert engine.intents_executed == 1
    client.active_subaccount.orders.create.assert_awaited_once()


@pytest.mark.asyncio
async def test_rpc_error_applies_exponential_backoff():
    inst = _make_inst()
    place_intent = OrderIntent(
        action="place",
        instrument_name=inst.instrument_name,
        direction=Direction.sell,
        amount=Decimal("0.1"),
        limit_price=Decimal("2.5"),
    )
    cfg = BotConfig(dry_run=False, tick_cooldown_sec=0.0)
    engine = OptionsBotEngine(cfg, _StubStrategy([place_intent]))
    engine._has_subaccount = True
    engine._instruments = {inst.instrument_name: inst}  # type: ignore[assignment]

    client = _make_mock_client()
    client.active_subaccount.orders.create = AsyncMock(side_effect=RuntimeError("RPC 11023"))

    await engine._process_instrument_tick(client, inst.instrument_name)  # type: ignore[arg-type]
    assert engine._consecutive_errors[inst.instrument_name] == 1
    assert client.active_subaccount.orders.create.await_count == 1

    # Immediate second tick should be skipped due to backoff (no RPC spam)
    await engine._process_instrument_tick(client, inst.instrument_name)  # type: ignore[arg-type]
    assert client.active_subaccount.orders.create.await_count == 1


def test_private_trade_callback_schedules_immediate_resync():
    engine = OptionsBotEngine(BotConfig(), _StubStrategy([]))
    assert not engine._resync_event.is_set()
    engine._on_private_trades([SimpleNamespace(trade_id="t1")])
    assert engine._resync_event.is_set()
