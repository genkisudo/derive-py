# Derive v3 Options Trading Bot (`bot/`)

A modular, async Python options trading bot framework built on `derive-py` with first-class support for Derive v3 **Risk Universes & Managers**, WebSocket streaming, pre-trade risk limits, reconnect resync, and safe dry-run mode.

## Architecture

| Module | Responsibility |
| --- | --- |
| `bot/config.py` | `BotConfig`, `OptionFilterConfig`, and `RiskConfig` dataclasses |
| `bot/universe.py` | Risk Universe & Manager resolution (`resolve_option_manager`, `validate_subaccount_for_options`, `filter_active_options`) following [Managers and Risk Universes](https://docs.derive.xyz/trading/managers-and-risk-universes) |
| `bot/risk.py` | Deterministic `RiskGuard` (size/notional/position/open-order/margin caps + Decimal quantization to `amount_step` and `tick_size`) |
| `bot/strategy.py` | Pluggable `OptionStrategy` ABC, `MarketSnapshot`, `OrderIntent`, and built-in `PassiveOptionQuoterStrategy` |
| `bot/engine.py` | `OptionsBotEngine` — WebSocket streaming (`ticker_slim` + `orderbook`), non-blocking event queue, reconnect resync, cancel-on-disconnect, and graceful shutdown |
| `bot/cli.py` | CLI commands: `universes`, `scan`, and `run` |

## Quickstart

### 1. Inspect Risk Universes & Managers for Options
Derive v3 scopes every subaccount to a `manager_id` within a `risk_universe_id` (skipping fallback universe `0`). Verify which manager supports `ETH-OPTION` and your collateral (`USDC`):

```bash
poetry run python -m bot universes --chain SEPOLIA --underlying ETH --collateral USDC
```

### 2. Scan Live Option Contracts (Mark Price, IV, Greeks)

```bash
poetry run python -m bot scan --chain SEPOLIA --underlying ETH --min-dte 1 --max-dte 30 --limit 10
```

### 3. Run the Bot in Safe Dry-Run Mode (Default)

```bash
cp .env.template .env
poetry run python -m bot run --underlying ETH --duration 30
```

Dry-run mode streams live WebSocket data, evaluates your strategy and `RiskGuard`, and logs `[DRY-RUN]` order intents without placing orders.

### 4. Go Live (Testnet first, then Mainnet)

Configure `.env` with your `DERIVE_WALLET`, `DERIVE_KEYSTORE` (or `DERIVE_SESSION_KEY`), `DERIVE_SUBACCOUNT_ID`, and `DERIVE_ETH_CHAIN` (`SEPOLIA` for testnet, `ETHEREUM` for mainnet), then pass `--live`:

```bash
poetry run python -m bot run --underlying ETH --live --order-size 0.1 --max-position 1
```

On startup in live mode, the bot automatically:
1. Validates your subaccount is not in fallback universe `0` and its `manager_id` supports `<UNDERLYING>-OPTION`.
2. Enables `cancel_on_disconnect` (unless `--no-cancel-on-disconnect` is passed).
3. Resyncs open orders and positions on any WebSocket reconnect.
4. Cancels all bot-labeled orders on `SIGINT`/`SIGTERM` (unless `--no-cancel-on-exit` is passed).

## Writing a Custom Options Strategy

Subclass `OptionStrategy` and pass it to `OptionsBotEngine`:

```python
import asyncio
from decimal import Decimal
from derive_py.data_types.generated_models import Direction, OrderType, TimeInForce
from bot import BotConfig, MarketSnapshot, OptionStrategy, OptionsBotEngine, OrderIntent


class MyDeltaStrategy(OptionStrategy):
    name = "my-delta-strategy"

    def on_tick(self, snapshot: MarketSnapshot) -> list[OrderIntent]:
        if snapshot.ticker is None or snapshot.ticker.option_pricing is None:
            return []
        delta = Decimal(str(snapshot.ticker.option_pricing.delta))
        if abs(delta) < Decimal("0.20") and snapshot.position_amount == 0:
            return [
                OrderIntent(
                    action="place",
                    instrument_name=snapshot.instrument.instrument_name,
                    direction=Direction.buy,
                    amount=Decimal("0.1"),
                    limit_price=Decimal(str(snapshot.ticker.mark_price)) * Decimal("0.95"),
                    order_type=OrderType.limit,
                    time_in_force=TimeInForce.post_only,
                    reason=f"low-delta entry (delta={delta})",
                )
            ]
        return []


asyncio.run(OptionsBotEngine(BotConfig(underlying="ETH", dry_run=True), MyDeltaStrategy()).run())
```
