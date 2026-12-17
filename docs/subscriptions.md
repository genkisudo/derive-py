# Derive v3 API — WebSocket Subscriptions Reference

> **Version:** `0.2.0`  
> **AsyncAPI:** `3.0.0`  
> **Source:** https://docs.derive.xyz/subscriptions.asyncapi.json

Generated AsyncAPI 3.0 spec for the Derive v3 WebSocket + HTTP POST API.

## Servers

| Name | Protocol | Host |
| --- | --- | --- |
| `production` | `wss` | `api.derive.xyz` |
| `testnet` | `wss` | `testnet.api.derive.xyz` |

## Table of Contents

- [Channels](#channels) (15 channels)
  - [`auctionsWatch`](#auctionswatch)
  - [`blockProposals`](#blockproposals)
  - [`marginWatch`](#marginwatch)
  - [`orderbook`](#orderbook)
  - [`spotFeed`](#spotfeed)
  - [`subaccountBalances`](#subaccountbalances)
  - [`subaccountBestQuotes`](#subaccountbestquotes)
  - [`subaccountOrders`](#subaccountorders)
  - [`subaccountQuotes`](#subaccountquotes)
  - [`subaccountTrades`](#subaccounttrades)
  - [`tickerSlim`](#tickerslim)
  - [`tradesByInstrument`](#tradesbyinstrument)
  - [`tradesByInstrumentTypeCurrency`](#tradesbyinstrumenttypecurrency)
  - [`walletBlockProposals`](#walletblockproposals)
  - [`walletRfqs`](#walletrfqs)
- [Schemas](#schemas) (44 schemas)

## Channels

### `auctionsWatch`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `auctions.watch`. Public channel that streams the live state of all ongoing liquidation and insolvency auctions across the exchange. Takes no parameters.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_auctionsWatch` | `send` | `auctionsWatchNotification` |
| `send_subscribe_auctionsWatch` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `auctionsWatchNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`AuctionResult`](#auctionresult)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `details` | [`AuctionDetails`](#auctiondetails) \| `null` | No |  |
| `state` | [`AuctionStateType`](#auctionstatetype) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `blockProposals`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `block_proposals`. Public channel that streams the listed block proposals. It sends a proposal when it is sent and when it ends: executed, cancelled or expired. It also sends it with status executing if the outcome of an accept is not known. An accept that fails and leaves the proposal open sends no event. Each event carries the whole proposal, in the public/get_block_proposals shape, and never shows a wallet, a subaccount or a signature. Takes no parameters.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_blockProposals` | `send` | `blockProposalsNotification` |
| `send_subscribe_blockProposals` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `blockProposalsNotification`

Payload schema: [`BlockProposalResultPublic`](#blockproposalresultpublic)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | The block trade, once the proposal executes. |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `currency` | `string` | Yes |  |
| `direction` | [`Direction`](#direction) | Yes | The maker's direction. The taker trades the opposite. |
| `expires_at_sec` | `integer` (int64) | Yes | The last second (UTC) at which the proposal can be accepted. |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `listed` | `boolean` | Yes | Whether the proposal is on the public list. |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `status` | [`BlockProposalStatus`](#blockproposalstatus) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `marginWatch`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `margin.watch`. Public channel that streams margin and mark-to-market state for all accounts, letting you monitor collateralization and liquidation risk across the exchange. Takes no parameters.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_marginWatch` | `send` | `marginWatchNotification` |
| `send_subscribe_marginWatch` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `marginWatchNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`MarginWatchResult`](#marginwatchresult)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `collaterals` | array<`any`> | Yes |  |
| `currency` | `string` | Yes |  |
| `initial_margin` | `string` | Yes |  |
| `maintenance_margin` | `string` | Yes |  |
| `margin_type` | `string` | Yes |  |
| `positions` | array<`any`> | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `subaccount_value` | `string` | Yes |  |
| `valuation_timestamp` | `integer` (int64) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `orderbook`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `orderbook.{instrument_name}.{group}.{depth}`. Public channel that periodically publishes aggregated bids and asks for a single instrument, where {instrument_name} is the market (e.g. ETH-PERP), {group} is the price-level aggregation size (1, 10, or 100), and {depth} is the number of levels returned per side (1, 10, 20, or 100).

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_orderbook` | `send` | `orderbookNotification` |
| `send_subscribe_orderbook` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `orderbookNotification`

Payload schema: [`OrderbookPayloadDoc`](#orderbookpayloaddoc)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `asks` | array<array<`string`>> | Yes |  |
| `bids` | array<array<`string`>> | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `publish_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (int64) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `spotFeed`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `spot_feed.{currency}`. Public channel that streams the spot price feed for a given underlying, where {currency} selects the asset (e.g. ETH or BTC).

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_spotFeed` | `send` | `spotFeedNotification` |
| `send_subscribe_spotFeed` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `spotFeedNotification`

Payload schema: [`SpotFeedPayload`](#spotfeedpayload)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `feeds` | map<`string`, [`SpotFeedEntry`](#spotfeedentry)> | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `subaccountBalances`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `{subaccount_id}.balances`. Private channel (requires authentication) that streams balance and position updates for one of your subaccounts, where {subaccount_id} is the numeric subaccount identifier.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_subaccountBalances` | `send` | `subaccountBalancesNotification` |
| `send_subscribe_subaccountBalances` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `subaccountBalancesNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`BalanceUpdate`](#balanceupdate)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `name` | `string` | Yes |  |
| `new_balance` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `previous_balance` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `update_type` | [`BalanceUpdateType`](#balanceupdatetype) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `subaccountBestQuotes`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `{subaccount_id}.best.quotes`. Private channel (requires authentication) that streams best-quote updates relevant to your subaccount, where {subaccount_id} is the numeric subaccount identifier.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_subaccountBestQuotes` | `send` | `subaccountBestQuotesNotification` |
| `send_subscribe_subaccountBestQuotes` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `subaccountBestQuotesNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`BestQuoteChannelResult`](#bestquotechannelresult)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `error` | [`RPCError`](#rpcerror) \| `null` | No |  |
| `result` | [`RfqGetBestQuoteResponse`](#rfqgetbestquoteresponse) \| `null` | No |  |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `subaccountOrders`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `{subaccount_id}.orders`. Private channel (requires authentication) that streams live order updates (opens, fills, cancels, and status changes) for your subaccount, where {subaccount_id} is the numeric subaccount identifier.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_subaccountOrders` | `send` | `subaccountOrdersNotification` |
| `send_subscribe_subaccountOrders` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `subaccountOrdersNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`Order`](#order)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `algo_duration_sec` | `integer` (int32) \| `null` | No |  |
| `algo_num_slices` | `integer` (int32) \| `null` | No |  |
| `algo_slices_completed` | `integer` (int32) \| `null` | No |  |
| `algo_type` | [`AlgoType`](#algotype) \| `null` | No |  |
| `amount` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `average_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `cancel_reason` | [`CancelReason`](#cancelreason) | No | _default: `""`_ |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `filled_amount` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `instrument_name` | `string` | Yes |  |
| `is_transfer` | `boolean` | Yes |  |
| `label` | `string` | No | _default: `""`_ |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `limit_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `max_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | Yes |  |
| `nonce` | `string` | Yes |  |
| `order_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `order_id` | `string` | Yes |  |
| `order_status` | [`OrderStatus`](#orderstatus) | Yes |  |
| `order_type` | [`OrderType`](#ordertype) | Yes |  |
| `quote_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `replaced_order_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signed_limit_price` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `time_in_force` | [`TimeInForce`](#timeinforce) | Yes |  |
| `trigger_price` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No |  |
| `trigger_reject_message` | `string` \| `null` | No |  |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `subaccountQuotes`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `{subaccount_id}.quotes`. Private channel (requires authentication) that streams updates to your RFQ quotes for a subaccount, where {subaccount_id} is the numeric subaccount identifier.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_subaccountQuotes` | `send` | `subaccountQuotesNotification` |
| `send_subscribe_subaccountQuotes` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `subaccountQuotesNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`QuotePublishResult`](#quotepublishresult)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No |  |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) \| `null` | No |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `fill_pct` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `is_transfer` | `boolean` | Yes |  |
| `label` | `string` | Yes |  |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `legs_hash` | `string` | Yes |  |
| `liquidity_role` | [`LiquidityRole`](#liquidityrole) | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | Yes |  |
| `nonce` | `string` | Yes |  |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | `string` | Yes |  |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `tx_hash` | `string` \| `null` | No |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `subaccountTrades`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `{subaccount_id}.trades`. Private channel (requires authentication) that streams your subaccount's own trade fills as they occur, where {subaccount_id} is the numeric subaccount identifier.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_subaccountTrades` | `send` | `subaccountTradesNotification` |
| `send_subscribe_subaccountTrades` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `subaccountTradesNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`Trade`](#trade)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No | Settlement batch status; `null` if processed by sequencer. |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_rebate` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `extra_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `index_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `instrument_name` | `string` | Yes |  |
| `is_transfer` | `boolean` | Yes |  |
| `label` | `string` | No | _default: `""`_ |
| `liquidity_role` | [`LiquidityRole`](#liquidityrole) | Yes |  |
| `mark_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `op_uuid` | `string` | Yes |  |
| `order_id` | `string` | Yes |  |
| `quote_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `realized_pnl` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `realized_pnl_excl_fees` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `rfq_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `trade_amount` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `trade_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `trade_id` | `string` | Yes |  |
| `trade_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `tx_hash` | `string` \| `null` | No |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `tickerSlim`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `ticker_slim.{instrument_name}.{interval}`. Public channel that streams a lightweight ticker (prices and key stats) for an instrument, where {instrument_name} is the market and {interval} is the update cadence in milliseconds (100 or 1000).

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_tickerSlim` | `send` | `tickerSlimNotification` |
| `send_subscribe_tickerSlim` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `tickerSlimNotification`

Payload schema: [`TickerSlimPayload`](#tickerslimpayload)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_ticker` | [`TickerSlimSnapshot`](#tickerslimsnapshot) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `tradesByInstrument`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `trades.{instrument_name}`. Public channel that streams the public trade tape for a single instrument, where {instrument_name} is the market whose fills you want to follow.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_tradesByInstrument` | `send` | `tradesByInstrumentNotification` |
| `send_subscribe_tradesByInstrument` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `tradesByInstrumentNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`PublicTrade`](#publictrade)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` \| `null` | No |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_rebate` | `string` | Yes |  |
| `extra_fee` | `string` | Yes |  |
| `index_price` | `string` | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `liquidity_role` | [`LiquidityRole2`](#liquidityrole2) | Yes |  |
| `mark_price` | `string` | Yes |  |
| `quote_id` | `string` \| `null` | No |  |
| `realized_pnl` | `string` | Yes |  |
| `realized_pnl_excl_fees` | `string` | Yes |  |
| `rfq_id` | `string` \| `null` | No |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `trade_amount` | `string` | Yes |  |
| `trade_fee` | `string` | Yes |  |
| `trade_id` | `string` | Yes |  |
| `trade_price` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `tradesByInstrumentTypeCurrency`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `trades.{instrument_type}.{currency}`. Public channel that streams public trades filtered by market category, where {instrument_type} is the kind of instrument (erc20, option, or perp) and {currency} is the underlying asset (e.g. ETH or BTC).

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_tradesByInstrumentTypeCurrency` | `send` | `tradesByInstrumentTypeCurrencyNotification` |
| `send_subscribe_tradesByInstrumentTypeCurrency` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `tradesByInstrumentTypeCurrencyNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`PublicTrade`](#publictrade)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` \| `null` | No |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_rebate` | `string` | Yes |  |
| `extra_fee` | `string` | Yes |  |
| `index_price` | `string` | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `liquidity_role` | [`LiquidityRole2`](#liquidityrole2) | Yes |  |
| `mark_price` | `string` | Yes |  |
| `quote_id` | `string` \| `null` | No |  |
| `realized_pnl` | `string` | Yes |  |
| `realized_pnl_excl_fees` | `string` | Yes |  |
| `rfq_id` | `string` \| `null` | No |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `trade_amount` | `string` | Yes |  |
| `trade_fee` | `string` | Yes |  |
| `trade_id` | `string` | Yes |  |
| `trade_price` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `walletBlockProposals`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `{wallet}.block_proposals`. Private channel (requires authentication) that streams the block proposals that you made or received as recipient_wallet, where {wallet} is your wallet address in EIP-55 checksummed form. The server does not normalize the case of the channel name, so a subscription with any other casing receives nothing. The maker and the recipient of a proposal receive it when it is sent and when it ends: executed, cancelled, declined or expired. They also receive it with status executing if the outcome of an accept is not known. An accept that fails and leaves the proposal open sends no event. Each event carries the whole proposal, in the private/get_block_proposals shape.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_walletBlockProposals` | `send` | `walletBlockProposalsNotification` |
| `send_subscribe_walletBlockProposals` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `walletBlockProposalsNotification`

Payload schema: [`BlockProposalPrivateResponse`](#blockproposalprivateresponse)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | The block trade, once the proposal executes. |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `currency` | `string` | Yes |  |
| `direction` | [`Direction`](#direction) | Yes | The maker's direction. The taker trades the opposite. |
| `expires_at_sec` | `integer` (int64) | Yes | The last second (UTC) at which the proposal can be accepted. |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `listed` | `boolean` | Yes | Whether the proposal is on the public list. |
| `maker_wallet` | [`Address`](#address) | Yes |  |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `recipient_wallet` | [`Address`](#address) \| `null` | No | The only wallet that can accept the proposal. Null if any wallet can. |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `status` | [`BlockProposalStatus`](#blockproposalstatus) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

### `walletRfqs`

**Address:** `/v3/ws` | **Tags:** `Channels`

Channel name: `{wallet}.rfqs`. Private channel (requires authentication) that streams RFQ (request-for-quote) updates for all subaccounts under a wallet, where {wallet} is your wallet address.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `receive_walletRfqs` | `send` | `walletRfqsNotification` |
| `send_subscribe_walletRfqs` | `receive` | `subscribeRequest`, `unsubscribeRequest` |

#### Messages

##### `walletRfqsNotification`

Pushed as a JSON array; each element has the fields below.

Payload schema: [`PublicRfq`](#publicrfq)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) | Yes |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `fill_rate` | `string` (decimal) \| `null` | Yes | Lifetime taker fill rate as a decimal string; null until the wallet has enough lifetime RFQs for the rate to be meaningful. |
| `filled_direction` | [`Direction`](#direction) \| `null` | No |  |
| `filled_pct` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`LegUnpricedParams`](#legunpricedparams)> | Yes |  |
| `partial_fill_step` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `recent_fill_rate` | `string` (decimal) \| `null` | Yes | Decayed-recent taker fill rate as a decimal string; null until enough recent RFQ activity has accumulated for the rate to be meaningful. |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `total_cost` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `valid_until` | `integer` (int64) | Yes |  |
| `wallet` | [`Address`](#address) | Yes |  |

##### `subscribeRequest`

Send to subscribe: list this channel's address (with the {param} segments filled, e.g. orderbook.ETH-PERP.10.20) in params.channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `unsubscribeRequest`

Send to unsubscribe: list the channel addresses to drop in params.channels, or omit it to unsubscribe from everything.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

## Schemas

### `Address`

20-byte Ethereum address as a 0x-prefixed lowercase hex string.

- **Type:** `string`
- **Constraints:** minLen: `42`, maxLen: `42`, pattern: `^0x[0-9a-fA-F]{40}$`

### `AlgoType`

- **Type:** `string` (enum)
- **Allowed values:** `"twap"`

### `AuctionDetails`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No |  |
| `estimated_bid_price` | `string` | Yes |  |
| `estimated_discount_pnl` | `string` | Yes |  |
| `estimated_mtm` | `string` | Yes |  |
| `estimated_percent_bid` | `string` | Yes |  |
| `margin_type` | `string` | Yes |  |
| `min_price_limit` | `string` | Yes |  |
| `risk_universe_id` | `integer` (uint32) | Yes | Risk universe of the auctioned account. A bid from a subaccount in any other universe is rejected.<br>_min: `0.0`_ |
| `subaccount_balances` | map<`string`, `string`> | Yes | Balance per asset name, as a decimal string. |

### `AuctionResult`

Payload for `auctions.watch`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `details` | [`AuctionDetails`](#auctiondetails) \| `null` | No |  |
| `state` | [`AuctionStateType`](#auctionstatetype) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |

### `AuctionStateType`

- **Type:** `string` (enum)
- **Allowed values:** `"ongoing"`, `"ended"`

### `BalanceUpdate`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `name` | `string` | Yes |  |
| `new_balance` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `previous_balance` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `update_type` | [`BalanceUpdateType`](#balanceupdatetype) | Yes |  |

### `BalanceUpdateType`

- **Type:** `string` (enum)
- **Allowed values:** `"trade"`, `"asset_deposit"`, `"asset_withdrawal"`, `"transfer"`, `"subaccount_deposit"`, `"subaccount_withdrawal"`, `"liquidation"`, `"liquidator"`, `"onchain_drift_fix"`, `"perp_settlement"`, `"option_settlement"`, `"interest_accrual"`, `"onchain_revert"`, `"double_revert"`

### `BatchStatus`

Batch lifecycle status — the single source of lifecycle truth for every operation in the batch (individual ops carry no status of their own). Each stage has a healthy variant and a corresponding `...Error` variant meaning that stage failed. Serialized as the variant name (string) in API responses.

- **Type:** `string` (enum)
- **Allowed values:** `"Batching"`, `"Executing"`, `"Da"`, `"Proving"`, `"Settling"`, `"Settled"`, `"BatchingError"`, `"ExecutingError"`, `"DaError"`, `"ProvingError"`, `"SettlingError"`, `"SettledError"`

### `BestQuoteChannelResult`

Payload for `{subaccount_id}.best.quotes`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `error` | [`RPCError`](#rpcerror) \| `null` | No |  |
| `result` | [`RfqGetBestQuoteResponse`](#rfqgetbestquoteresponse) \| `null` | No |  |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |

### `BlockProposalPrivateResponse`

A block proposal as its maker and its recipient see it.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | The block trade, once the proposal executes. |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `currency` | `string` | Yes |  |
| `direction` | [`Direction`](#direction) | Yes | The maker's direction. The taker trades the opposite. |
| `expires_at_sec` | `integer` (int64) | Yes | The last second (UTC) at which the proposal can be accepted. |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `listed` | `boolean` | Yes | Whether the proposal is on the public list. |
| `maker_wallet` | [`Address`](#address) | Yes |  |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `recipient_wallet` | [`Address`](#address) \| `null` | No | The only wallet that can accept the proposal. Null if any wallet can. |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `status` | [`BlockProposalStatus`](#blockproposalstatus) | Yes |  |

### `BlockProposalResultPublic`

A block proposal as every other wallet sees it.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | The block trade, once the proposal executes. |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `currency` | `string` | Yes |  |
| `direction` | [`Direction`](#direction) | Yes | The maker's direction. The taker trades the opposite. |
| `expires_at_sec` | `integer` (int64) | Yes | The last second (UTC) at which the proposal can be accepted. |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `listed` | `boolean` | Yes | Whether the proposal is on the public list. |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `status` | [`BlockProposalStatus`](#blockproposalstatus) | Yes |  |

### `BlockProposalStatus`

**oneOf** of:

- `string` enum(`"open"`, `"executing"`, `"executed"`, `"expired"`)
- `string` enum(`"cancelled"`) — By the maker.
- `string` enum(`"declined"`) — By the recipient.

### `CancelReason`

- **Type:** `string` (enum)
- **Allowed values:** `""`, `"user_request"`, `"mmp_trigger"`, `"insufficient_margin"`, `"signed_max_fee_too_low"`, `"cancel_on_disconnect"`, `"ioc_or_market_partial_fill"`, `"session_key_deregistered"`, `"subaccount_withdrawn"`, `"compliance"`, `"trigger_failed"`, `"validation_failed"`, `"algo_completed"`, `"max_crossed_orders"`

### `DailyTradingStatistics`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `c` | `string` (decimal) | Yes | Number of contracts traded during last 24 hours |
| `h` | `string` (decimal) | Yes | Highest trade price during last 24h |
| `l` | `string` (decimal) | Yes | Lowest trade price during last 24h |
| `n` | `integer` (uint64) | Yes | Number of trades during last 24h<br>_min: `0.0`_ |
| `oi` | `string` (decimal) | Yes | Current total open interest |
| `p` | `string` (decimal) | Yes | Options: 24hr percent change in premium; Perps: 24hr percent change in mark price |
| `pr` | `string` (decimal) | Yes | Premium volume traded during last 24 hours |
| `v` | `string` (decimal) | Yes | Notional volume traded during last 24 hours |

### `Direction`

- **Type:** `string` (enum)
- **Allowed values:** `"buy"`, `"sell"`

### `JsonRpcId`

**anyOf** of:

- `string`
- `number`
- `null`

### `LegUnpricedParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `direction` | [`Direction`](#direction) | Yes |  |
| `instrument_name` | `string` | Yes |  |

### `LiquidityRole`

- **Type:** `string` (enum)
- **Allowed values:** `"maker"`, `"taker"`

### `LiquidityRole2`

- **Type:** `string` (enum)
- **Allowed values:** `"maker"`, `"taker"`

### `MarginWatchResult`

Payload for `margin.watch`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `collaterals` | array<`any`> | Yes |  |
| `currency` | `string` | Yes |  |
| `initial_margin` | `string` | Yes |  |
| `maintenance_margin` | `string` | Yes |  |
| `margin_type` | `string` | Yes |  |
| `positions` | array<`any`> | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `subaccount_value` | `string` | Yes |  |
| `valuation_timestamp` | `integer` (int64) | Yes |  |

### `OptionPricing`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `ai` | `string` | Yes | Implied volatility of the current best ask. |
| `bi` | `string` | Yes | Implied volatility of the current best bid. |
| `d` | `string` | Yes | Delta of the option. |
| `df` | `string` | Yes | Discount factor used to calculate the option premium. |
| `f` | `string` | Yes | Forward price used to calculate the option premium. |
| `g` | `string` | Yes | Gamma of the option. |
| `i` | `string` | Yes | Implied volatility of the option. |
| `m` | `string` | Yes | Mark price of the option. |
| `r` | `string` | Yes | Rho of the option. |
| `t` | `string` | Yes | Theta of the option. |
| `v` | `string` | Yes | Vega of the option. |

### `Order`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `algo_duration_sec` | `integer` (int32) \| `null` | No |  |
| `algo_num_slices` | `integer` (int32) \| `null` | No |  |
| `algo_slices_completed` | `integer` (int32) \| `null` | No |  |
| `algo_type` | [`AlgoType`](#algotype) \| `null` | No |  |
| `amount` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `average_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `cancel_reason` | [`CancelReason`](#cancelreason) | No | _default: `""`_ |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `filled_amount` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `instrument_name` | `string` | Yes |  |
| `is_transfer` | `boolean` | Yes |  |
| `label` | `string` | No | _default: `""`_ |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `limit_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `max_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | Yes |  |
| `nonce` | `string` | Yes |  |
| `order_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `order_id` | `string` | Yes |  |
| `order_status` | [`OrderStatus`](#orderstatus) | Yes |  |
| `order_type` | [`OrderType`](#ordertype) | Yes |  |
| `quote_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `replaced_order_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signed_limit_price` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `time_in_force` | [`TimeInForce`](#timeinforce) | Yes |  |
| `trigger_price` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No |  |
| `trigger_reject_message` | `string` \| `null` | No |  |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No |  |

### `OrderStatus`

- **Type:** `string` (enum)
- **Allowed values:** `"open"`, `"filled"`, `"rejected"`, `"cancelled"`, `"expired"`, `"untriggered"`, `"algo_active"`

### `OrderType`

- **Type:** `string` (enum)
- **Allowed values:** `"limit"`, `"market"`

### `OrderbookPayloadDoc`

Mirror of `OrderbookPayload`: each book level is a `[price, amount]` string pair, matching the v2 wire format.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `asks` | array<array<`string`>> | Yes |  |
| `bids` | array<array<`string`>> | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `publish_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (int64) | Yes |  |

### `PricedLegParamsAndResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `direction` | [`Direction`](#direction) | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |

### `PublicQuote`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) | Yes |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `fill_pct` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `legs_hash` | `string` | Yes |  |
| `liquidity_role` | [`LiquidityRole`](#liquidityrole) | Yes |  |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `wallet` | [`Address`](#address) | Yes |  |

### `PublicRfq`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) | Yes |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `fill_rate` | `string` (decimal) \| `null` | Yes | Lifetime taker fill rate as a decimal string; null until the wallet has enough lifetime RFQs for the rate to be meaningful. |
| `filled_direction` | [`Direction`](#direction) \| `null` | No |  |
| `filled_pct` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`LegUnpricedParams`](#legunpricedparams)> | Yes |  |
| `partial_fill_step` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `recent_fill_rate` | `string` (decimal) \| `null` | Yes | Decayed-recent taker fill rate as a decimal string; null until enough recent RFQ activity has accumulated for the rate to be meaningful. |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `total_cost` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `valid_until` | `integer` (int64) | Yes |  |
| `wallet` | [`Address`](#address) | Yes |  |

### `PublicTrade`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` \| `null` | No |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_rebate` | `string` | Yes |  |
| `extra_fee` | `string` | Yes |  |
| `index_price` | `string` | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `liquidity_role` | [`LiquidityRole2`](#liquidityrole2) | Yes |  |
| `mark_price` | `string` | Yes |  |
| `quote_id` | `string` \| `null` | No |  |
| `realized_pnl` | `string` | Yes |  |
| `realized_pnl_excl_fees` | `string` | Yes |  |
| `rfq_id` | `string` \| `null` | No |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `trade_amount` | `string` | Yes |  |
| `trade_fee` | `string` | Yes |  |
| `trade_id` | `string` | Yes |  |
| `trade_price` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

### `QuotePublishResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No |  |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) \| `null` | No |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `fill_pct` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `is_transfer` | `boolean` | Yes |  |
| `label` | `string` | Yes |  |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `legs_hash` | `string` | Yes |  |
| `liquidity_role` | [`LiquidityRole`](#liquidityrole) | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | Yes |  |
| `nonce` | `string` | Yes |  |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | `string` | Yes |  |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `tx_hash` | `string` \| `null` | No |  |

### `RFQCancelReason`

- **Type:** `string` (enum)
- **Allowed values:** `""`, `"user_request"`, `"insufficient_margin"`, `"signed_max_fee_too_low"`, `"mmp_trigger"`, `"cancel_on_disconnect"`, `"session_key_deregistered"`, `"subaccount_withdrawn"`, `"rfq_no_longer_open"`, `"compliance"`, `"validation_failed"`

### `RFQStatus`

- **Type:** `string` (enum)
- **Allowed values:** `"open"`, `"filled"`, `"cancelled"`, `"expired"`

### `RPCError`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `code` | `integer` (int64) | Yes |  |
| `data` | `string` \| `null` | No |  |
| `message` | `string` | Yes |  |

### `RfqGetBestQuoteResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `best_quote` | [`PublicQuote`](#publicquote) \| `null` | No |  |
| `direction` | [`Direction`](#direction) | Yes |  |
| `down_liquidation_price` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `estimated_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `estimated_realized_pnl` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `estimated_realized_pnl_excl_fees` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `estimated_total_cost` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `filled_pct` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `invalid_reason` | `string` \| `null` | No |  |
| `is_valid` | `boolean` | Yes |  |
| `orderbook_total_cost` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `post_initial_margin` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `post_liquidation_price` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `pre_initial_margin` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `suggested_max_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `up_liquidation_price` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |

### `SpotFeedEntry`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `confidence` | `string` | Yes |  |
| `confidence_prev_daily` | `string` | Yes |  |
| `price` | `string` | Yes |  |
| `price_prev_daily` | `string` | Yes |  |
| `timestamp_prev_daily` | `integer` (int64) | Yes |  |

### `SpotFeedPayload`

Payload for `spot_feed.{currency}` (and `spot_feed.ALL`).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `feeds` | map<`string`, [`SpotFeedEntry`](#spotfeedentry)> | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |

### `SubscribeParams`

Params for `subscribe`. `channels` is the required list of channel names to subscribe to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `channels` | array<`string`> | Yes |  |

### `TickerSlimPayload`

Payload for `ticker_slim.{instrument}.{interval}`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_ticker` | [`TickerSlimSnapshot`](#tickerslimsnapshot) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |

### `TickerSlimSnapshot`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `A` | `string` | Yes | Amount of contracts / tokens available at the best ask price. |
| `B` | `string` | Yes | Amount of contracts / tokens available at the best bid price. |
| `I` | `string` | Yes | Index price. |
| `M` | `string` | Yes | Mark price. |
| `a` | `string` | Yes | Best ask price. |
| `b` | `string` | Yes | Best bid price. |
| `f` | `string` \| `null` | No | Current hourly funding rate (perpetuals only; `null` otherwise). |
| `maxp` | `string` | Yes | Maximum price at which an aggressive buyer can be matched. Any portion of a market order that would execute above this price is cancelled. A limit buy order with limit price above this value is treated as post only (i.e. it is rejected if it would cross any existing resting order). |
| `minp` | `string` | Yes | Minimum price at which an aggressive seller can be matched. Any portion of a market order that would execute below this price is cancelled. A limit sell order with limit price below this value is treated as post only (i.e. it is rejected if it would cross any existing resting order). |
| `option_pricing` | [`OptionPricing`](#optionpricing) \| `null` | No | Option greeks and implied vols (options only; `null` otherwise). |
| `stats` | [`DailyTradingStatistics`](#dailytradingstatistics) | Yes | Trailing 24-hour trading statistics. |
| `t` | `integer` (int64) | Yes | Snapshot creation timestamp, in milliseconds since the Unix epoch. |

### `TimeInForce`

- **Type:** `string` (enum)
- **Allowed values:** `"gtc"`, `"post_only"`, `"fok"`, `"ioc"`

### `Trade`

Info that the user expects to get delivered when requesting trade info.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No | Settlement batch status; `null` if processed by sequencer. |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_rebate` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `extra_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `index_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `instrument_name` | `string` | Yes |  |
| `is_transfer` | `boolean` | Yes |  |
| `label` | `string` | No | _default: `""`_ |
| `liquidity_role` | [`LiquidityRole`](#liquidityrole) | Yes |  |
| `mark_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `op_uuid` | `string` | Yes |  |
| `order_id` | `string` | Yes |  |
| `quote_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `realized_pnl` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `realized_pnl_excl_fees` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `rfq_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `trade_amount` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `trade_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `trade_id` | `string` | Yes |  |
| `trade_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `tx_hash` | `string` \| `null` | No |  |

### `TriggerPriceType`

- **Type:** `string` (enum)
- **Allowed values:** `"mark"`, `"index"`

### `TriggerType`

- **Type:** `string` (enum)
- **Allowed values:** `"stoploss"`, `"takeprofit"`

### `UnsubscribeParams`

Params for `unsubscribe`. `channels` is optional.

When omitted (or null) the connection unsubscribes from all channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `channels` | array<`string`> \| `null` | No | _default: `null`_ |
