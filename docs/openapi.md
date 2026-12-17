# Derive v3 API — OpenAPI Reference

> **Version:** `0.2.0`  
> **OpenAPI:** `3.1.0`  
> **Source:** https://docs.derive.xyz/openapi.json

JSON-RPC 2.0 methods, served over WebSocket and HTTP POST.

## Servers

| URL | Description |
| --- | --- |
| `https://api.derive.xyz/v3` | Production (HTTP POST base) |
| `https://testnet.api.derive.xyz/v3` | Testnet (HTTP POST base) |

## Authentication

Private endpoints require the following HTTP headers:

| Scheme | Header | Type | Description |
| --- | --- | --- | --- |
| `DeriveWallet` | `X-DeriveWallet` (`header`) | `apiKey` | The wallet the request acts for. |
| `DeriveTimestamp` | `X-DeriveTimestamp` (`header`) | `apiKey` | The current time in milliseconds, as a decimal string. |
| `DeriveSignature` | `X-DeriveSignature` (`header`) | `apiKey` | EIP-191 signature of the timestamp, by the wallet or one of its session keys. |

## Table of Contents

- [Subaccounts](#subaccounts) (11 endpoints)
- [Session Keys](#session-keys) (5 endpoints)
- [Account](#account) (1 endpoint)
- [Orderbook](#orderbook) (19 endpoints)
- [RFQ](#rfq) (28 endpoints)
- [Liquidations](#liquidations) (4 endpoints)
- [Vault Shareholders](#vault-shareholders) (11 endpoints)
- [Vault Curators](#vault-curators) (9 endpoints)
- [History](#history) (8 endpoints)
- [Market Maker Protection](#market-maker-protection) (3 endpoints)
- [Transfers & Withdrawals](#transfers--withdrawals) (10 endpoints)
- [Onchain Actions](#onchain-actions) (6 endpoints)
- [System](#system) (6 endpoints)
- [Market Data](#market-data) (16 endpoints)
- [Maker Scoring](#maker-scoring) (2 endpoints)
- [Referrals](#referrals) (2 endpoints)
- [Other](#other) (1 endpoint)
- [Schemas](#schemas) (371 schemas)

## Subaccounts

List, inspect, and label subaccounts, portfolios, positions, and collateral.

### `POST /private/change_subaccount_label`

Updates the human-readable label for a subaccount. The label must be at most 16 characters, otherwise an invalid-params error is returned. Requires a signed session key with account-info scope; on success it echoes back the subaccount ID and the new label.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`ChangeSubaccountLabelRequest`](#changesubaccountlabelrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PrivateChangeSubaccountLabelResponse`](#privatechangesubaccountlabelresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/delete_subaccount`

Permanently deletes one of the caller's subaccounts via a signed action. The subaccount must be fully wound down: no balances or debt, no open orders, RFQs, or quotes, not a vault, not under auction, and not the wallet's fallback subaccount. Deletion never moves value; subaccount ids are never reused. This is an owner-or-admin operation (session keys need the admin scope).

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`DeleteSubaccountRequest`](#deletesubaccountrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`DeleteSubaccountResponse`](#deletesubaccountresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_all_portfolios`

Returns the complete portfolio (same shape as get_subaccount) for every subaccount owned by the given wallet, including valuations, margin figures, open orders, positions, and collaterals. If an individual subaccount's portfolio cannot be built, it is returned as a placeholder entry with failed_to_fetch set to true rather than failing the whole request.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetAllPortfoliosRequest`](#getallportfoliosrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

#### Responses

- **`200`** — Success: array<[`Subaccount`](#subaccount)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_collaterals`

Returns the subaccount ID and the list of its collateral balances, including each asset's amount and current value valued against live feed data. A lighter alternative to get_subaccount when only collateral holdings are needed.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetCollateralsRequest`](#getcollateralsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PrivateGetCollateralsResponse`](#privategetcollateralsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_margin`

Calculates net initial and maintenance margin for a subaccount before and after an optional simulated state change (position and/or collateral deltas), and whether that change would pass the margin requirement. Values are net margin — mark-to-market value minus the requirement — so positive means healthy. Does not take open-order margin into account. Margins use the subaccount's manager's params. Set is_delayed_liquidation to use its delayed-liquidation override instead, as order checks do; the request is rejected for a subaccount without one.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PrivateGetMarginRequest`](#privategetmarginrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `is_delayed_liquidation` | `boolean` | No | `true` margins under the subaccount's delayed-liquidation override, as order checks do. Rejected for a subaccount without one.<br>_default: `false`_ |
| `simulated_collateral_changes` | array<[`SimulatedCollateralRequest`](#simulatedcollateralrequest)> \| `null` | No | Optional collateral deltas to simulate deposits / withdrawals / spot trades. |
| `simulated_position_changes` | array<[`SimulatedPositionRequest`](#simulatedpositionrequest)> \| `null` | No | Optional position deltas to simulate perp / option trades. |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`GetMarginResponse`](#getmarginresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_positions`

Returns the subaccount ID and the list of its active positions, including size, mark price, average price, unrealized and realized PnL, and Greeks where applicable, valued against live feed data at request time. A lighter alternative to get_subaccount when only positions are needed.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetPositionsRequest`](#getpositionsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PrivateGetPositionsResponse`](#privategetpositionsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_subaccount`

Returns the complete portfolio for a single subaccount: its label, manager and risk-universe identifiers, margin type and liquidation status, aggregate valuation and margin figures (positions, collaterals, initial and maintenance margin, open-order margin) as decimal strings, plus the full lists of open orders, positions, and collateral balances. Margin, mark price, and Greek values are computed from live feed data at request time.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetSubaccountRequest`](#getsubaccountrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`Subaccount`](#subaccount)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_subaccounts`

Returns the wallet address and the sorted list of subaccount IDs owned by that wallet. Yields an empty list if the wallet has no subaccounts.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetSubaccountsRequest`](#getsubaccountsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

#### Responses

- **`200`** — Success: [`PrivateGetSubaccountsResponse`](#privategetsubaccountsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_margin`

Calculates net initial and maintenance margin for a fully simulated portfolio under a chosen margin type (SM or PM2; market selects the currency a PM2 manager must cover), optionally with a further simulated state change layered on top. Values are net margin — mark-to-market value minus the requirement — so positive means healthy. Does not take open-order margin into account.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicGetMarginRequest`](#publicgetmarginrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `margin_type` | `string` | Yes | `SM` (standard margin) or `PM2` (portfolio margin). |
| `market` | `string` \| `null` | No | Currency the manager must cover; required for PM2.<br>_default: `null`_ |
| `simulated_collateral_changes` | array<[`SimulatedCollateralRequest`](#simulatedcollateralrequest)> \| `null` | No | Optional collateral deltas to simulate deposits / withdrawals / spot trades. |
| `simulated_collaterals` | array<[`SimulatedCollateralRequest`](#simulatedcollateralrequest)> | Yes | Collaterals of the simulated portfolio. |
| `simulated_position_changes` | array<[`SimulatedPositionRequest`](#simulatedpositionrequest)> \| `null` | No | Optional position deltas to simulate perp / option trades. |
| `simulated_positions` | array<[`SimulatedPositionRequest`](#simulatedpositionrequest)> | Yes | Positions of the simulated portfolio. |

#### Responses

- **`200`** — Success: [`GetMarginResponse`](#getmarginresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_subaccounts`

Returns the wallet address and the sorted list of all subaccount IDs owned by that wallet. Yields an empty list if the wallet has no subaccounts. Public endpoint, no authentication required.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicGetSubaccountsRequest`](#publicgetsubaccountsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

#### Responses

- **`200`** — Success: [`PrivateGetSubaccountsResponse`](#privategetsubaccountsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_wallet`

Returns the wallet address that owns `subaccount_id`; the reverse of `public/get_subaccounts`. Returns a subaccount-not-found error if the subaccount does not exist. The result can be up to 60 seconds old. Public endpoint, no authentication required.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicGetWalletRequest`](#publicgetwalletrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PublicGetWalletResponse`](#publicgetwalletresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Session Keys

Register, edit, and list delegated signing keys.

### `POST /private/edit_session_key`

Updates an existing session key's label, IP allowlist, and/or off-chain scopes for a given wallet; it cannot change on-chain (protocol) scopes, for which you must re-register with private/set_session_key. Editing only the label needs account-info permission, while changing the IP allowlist or off-chain scopes requires admin/owner authorization. Returns the updated session key details.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`EditSessionKeyRequest`](#editsessionkeyrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `ip_whitelist` | array<`string`> \| `null` | No | _default: `null`_ |
| `label` | `string` \| `null` | No | Send `null` to clear the label; omit the field to leave it unchanged.<br>_default: `null`_ |
| `offchain_scopes` | array<`string`> \| `null` | No | _default: `null`_ |
| `public_session_key` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`SessionKey`](#sessionkey)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/session_keys`

Returns every session key registered to the given wallet, including expired and not-yet-activated keys, each with its public address, scopes, expiry, label, IP allowlist, and permitted subaccounts.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SessionKeysRequest`](#sessionkeysrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`PrivateSessionKeysResponse`](#privatesessionkeysresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/set_session_key`

Authorizes a new session key for a wallet from a signed action, granting it a set of on-chain (protocol) scopes and off-chain scopes with an expiry, an optional label, an optional IP allowlist, and an optional list of subaccounts it may act on (defaults to all of the wallet's subaccounts). Send the signed action fields (nonce, signer, signature, signature expiry, and module) alongside the requested scopes; the endpoint returns the registered key's public address and its granted scopes, expiry, allowlist, label, and subaccounts.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SetSessionKeyRequest`](#setsessionkeyrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `ip_whitelist` | array<`string`> \| `null` | No |  |
| `label` | `string` \| `null` | No |  |
| `nonce` | `string` | Yes |  |
| `offchain_scopes` | array<`string`> | Yes | Off-chain scopes which are validated in backend only |
| `protocol_scopes` | array<`string`> | Yes | Scopes granted to the session key, validated by the protocol. Each is a string like `"trade:orderbook:all"`. |
| `public_session_key` | `string` | Yes | Session key address being authorized. |
| `signature` | `string` | Yes | 0x-prefixed hex, 65-byte r\|\|s\|\|v. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_ids` | array<`integer` (uint64)> \| `null` | No |  |
| `wallet` | `string` | Yes | Wallet the session key is being registered for. |

#### Responses

- **`200`** — Success: [`PrivateSetSessionKeyResponse`](#privatesetsessionkeyresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/set_session_key_debug`

Takes the same params as private/set_session_key and rebuilds the session-key Action without executing anything, returning the EIP-712 encoded_data, encoded_data_hashed, action_hash, typed_data_hash, domain_separator, action_typehash, module, owner and expected_signer, plus the decoded session key, expiry, protocol scopes and subaccounts. Byte-compare these against your local computation to find why a signature is rejected. Requires a logged-in session.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SetSessionKeyRequest`](#setsessionkeyrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `ip_whitelist` | array<`string`> \| `null` | No |  |
| `label` | `string` \| `null` | No |  |
| `nonce` | `string` | Yes |  |
| `offchain_scopes` | array<`string`> | Yes | Off-chain scopes which are validated in backend only |
| `protocol_scopes` | array<`string`> | Yes | Scopes granted to the session key, validated by the protocol. Each is a string like `"trade:orderbook:all"`. |
| `public_session_key` | `string` | Yes | Session key address being authorized. |
| `signature` | `string` | Yes | 0x-prefixed hex, 65-byte r\|\|s\|\|v. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_ids` | array<`integer` (uint64)> \| `null` | No |  |
| `wallet` | `string` | Yes | Wallet the session key is being registered for. |

#### Responses

- **`200`** — Success: [`SetSessionKeyDebugResponse`](#setsessionkeydebugresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_wallets_from_session_key`

Public lookup that returns the wallet addresses a given session key is registered to, sorted by expiry, with expired keys omitted. An optional scope filter narrows results to keys holding that off-chain scope; returns an error if no matching, unexpired keys exist.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetWalletsFromSessionKeyRequest`](#getwalletsfromsessionkeyrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `public_session_key` | `string` | Yes |  |
| `scope` | [`OffchainKeyScope`](#offchainkeyscope) \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`PublicGetWalletsFromSessionKeyResponse`](#publicgetwalletsfromsessionkeyresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Account

Wallet-level account information and settings.

### `POST /private/get_account`

Returns account-level information for a given wallet address: the list of its subaccount IDs, WebSocket rate limits (matching, non-matching, perp, and option messages per second) and any per-endpoint overrides, cancel-on-disconnect and RFQ-maker flags, the account creation timestamp, and a fee_info block with fee discounts and per-instrument maker/taker fee overrides expressed as decimals. Returns an account-not-found error if the wallet has never been registered.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetAccountRequest`](#getaccountrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

#### Responses

- **`200`** — Success: [`PrivateGetAccountResponse`](#privategetaccountresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Orderbook

Place, replace, cancel, and query orders, trigger orders, and algos.

### `POST /private/batch_order`

Places, replaces and cancels orders for one subaccount in a single request. `orders` holds post-only limit orders and `cancels` holds open orders to cancel, each by order_id and instrument_name; together they hold 1 to 1000 items. Each order is a signed private/order payload; an order that also sets order_id_to_cancel or nonce_to_cancel replaces that open order, which must be on the same instrument. Every order must use the batch subaccount_id, the same signer, time_in_force post_only and order_type limit, with no trigger or algo fields, reduce_only or is_atomic_signing. The batch is checked as a whole first, including margin; open orders that it cancels or replaces do not count. If a check fails, no order is placed or cancelled, and the error data names the failing order as `index=<n>` or the failing cancel as `cancel index=<n>`. A batch of cancels alone has no margin check. Otherwise, on each instrument the cancels apply before the orders. Returns one result per order with its nonce, order_id, status (open, rejected with its error, or pending if it had no result yet), final limit_price and cancelled_order_id, and one result per cancel with its order_id and status (cancelled, rejected with its error, or pending). A cancel of an order that is not open on the named instrument is rejected and does not affect the rest of the batch. A replace cancels its old order even when the new order is then rejected. A batch costs one matching rate-limit point per order or cancel for its first 10 items, then one point per started 10 items, so it never costs more than the same requests sent one by one. Requires Orderbook trade scope for the instrument of every order; a batch of cancels alone requires any trade scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`BatchOrderRequest`](#batchorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancels` | array<[`BatchCancelRequest`](#batchcancelrequest)> | No | Open orders to cancel. `orders` and `cancels` hold 1 to 1000 items in total. |
| `orders` | array<[`ReplaceOrderRequest`](#replaceorderrequest)> | No | Post-only limit orders, all with the same signer. An order with `order_id_to_cancel` or `nonce_to_cancel` replaces that order. |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`BatchOrderResponse`](#batchorderresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel`

Cancels one resting order identified by order_id, subaccount_id and instrument_name. Requires any trade scope on the session; returns the cancelled order with its final status.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelOrderRequest`](#cancelorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`Order`](#order)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_algo_order`

Cancels a single active algo order identified by order_id and subaccount_id, stopping any further child-order execution. Requires any trade scope; returns the cancelled order.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelAlgoOrderRequest`](#cancelalgoorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`Order`](#order)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_all`

Cancels every open order on the given subaccount. Optional cancel_trigger_orders and cancel_algo_orders flags additionally clear the subaccount's trigger and algo orders in the same call. Requires any trade scope; returns "ok" on success.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelAllRequest`](#cancelallrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancel_algo_orders` | `boolean` \| `null` | No | _default: `null`_ |
| `cancel_trigger_orders` | `boolean` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`CancelAllResponse`](#cancelallresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_all_algo_orders`

Cancels every active algo order on the given subaccount. Requires any trade scope; returns "ok" on success.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelAllAlgoOrdersRequest`](#cancelallalgoordersrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`CancelAllAlgoOrdersResponse`](#cancelallalgoordersresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_all_trigger_orders`

Cancels every pending trigger order on the given subaccount. Requires any trade scope; returns "ok" on success.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelAllTriggerOrdersRequest`](#cancelalltriggerordersrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`CancelAllTriggerOrdersResponse`](#cancelalltriggerordersresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_by_instrument`

Cancels every open order for a subaccount on a single instrument. Requires any trade scope; returns the number of orders cancelled.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelByInstrumentRequest`](#cancelbyinstrumentrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`CancelByInstrumentResponse`](#cancelbyinstrumentresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_by_label`

Cancels a subaccount's open orders that carry the given client label, optionally scoped to a single instrument_name. When an instrument is supplied the call is acknowledged with the number of orders cancelled; without one it runs as a bulk fire-and-forget cancel and returns a -1 sentinel count. Requires any trade scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelByLabelRequest`](#cancelbylabelrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `label` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`CancelByLabelResponse`](#cancelbylabelresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_by_nonce`

Cancels a single order identified by its signing nonce, instrument_name and subaccount_id. The owning wallet is taken from the authenticated session rather than the request. Requires any trade scope; returns the cancelled order.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelByNonceRequest`](#cancelbynoncerequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`CancelByNonceResponse`](#cancelbynonceresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_trigger_order`

Cancels a single pending trigger order identified by order_id and subaccount_id. Requires any trade scope; returns the cancelled order.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelTriggerOrderRequest`](#canceltriggerorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`Order`](#order)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_algo_orders`

Returns all active algo orders (e.g. time-sliced execution orders) for the given subaccount as a flat list. Read-only query.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetAlgoOrdersRequest`](#getalgoordersrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: array<[`Order`](#order)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_open_orders`

Returns all currently open orders for the given subaccount, including each order's instrument, direction, prices, amounts and status. Only orders resting on the order book are returned: pending trigger orders that have not yet fired are available from get_trigger_orders, and active algo orders from get_algo_orders. Once a trigger order fires, the resulting order appears here if it rests on the book rather than filling immediately; algo orders execute as IOC slices and so never rest here. Read-only query.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetOpenOrdersRequest`](#getopenordersrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`AggregatedOrdersResult`](#aggregatedordersresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_order`

Returns one order (active or completed) by order_id and subaccount_id; the subaccount filter enforces ownership. Returns the order or an order-does-not-exist error.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetOrderRequest`](#getorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`Order`](#order)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_trigger_orders`

Returns all pending trigger (conditional) orders for the given subaccount that have not yet fired. Read-only query.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetTriggerOrdersRequest`](#gettriggerordersrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`AggregatedTriggerOrdersResult`](#aggregatedtriggerordersresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/order`

Submits a signed limit or market order for a subaccount, specifying instrument, direction, amount, limit price and max fee, plus optional flags like time-in-force, reduce-only, post-only and MMP. The same endpoint also creates trigger orders (via trigger_type/trigger_price) and algo orders (via algo_type), though the two cannot be combined in one request. Requires a signed order payload and Orderbook trade scope for the instrument's asset; returns the created order with its assigned id and current status.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CreateOrderRequest`](#createorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `algo_duration_sec` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_num_slices` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_type` | [`AlgoType`](#algotype) \| `null` | No | _default: `null`_ |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` \| `null` | No | _default: `null`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes |  |
| `is_atomic_signing` | `boolean` \| `null` | No | _default: `null`_ |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string (e.g. `"3100.5"`) or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` \| `null` | No | Tags the order for market maker protection. Only tagged orders are cancelled by cancel on disconnect.<br>_default: `null`_ |
| `nonce` | `string` | Yes |  |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` \| `null` | No | _default: `null`_ |
| `referral_code` | `string` \| `null` | No | _default: `null`_ |
| `reject_post_only` | `boolean` \| `null` | No | _default: `null`_ |
| `reject_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No | _default: `null`_ |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`OrderCreatedResponse`](#ordercreatedresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/order_debug`

Takes the same params as private/order and rebuilds the order Action without executing anything, returning the EIP-712 encoded_data, encoded_data_hashed, action_hash, typed_data_hash, domain_separator, action_typehash, module, owner and expected_signer, plus the decoded order action data. Byte-compare these against your local computation to find why a signature is rejected. Requires a logged-in session; no trade scope needed.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CreateOrderRequest`](#createorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `algo_duration_sec` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_num_slices` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_type` | [`AlgoType`](#algotype) \| `null` | No | _default: `null`_ |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` \| `null` | No | _default: `null`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes |  |
| `is_atomic_signing` | `boolean` \| `null` | No | _default: `null`_ |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string (e.g. `"3100.5"`) or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` \| `null` | No | Tags the order for market maker protection. Only tagged orders are cancelled by cancel on disconnect.<br>_default: `null`_ |
| `nonce` | `string` | Yes |  |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` \| `null` | No | _default: `null`_ |
| `referral_code` | `string` \| `null` | No | _default: `null`_ |
| `reject_post_only` | `boolean` \| `null` | No | _default: `null`_ |
| `reject_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No | _default: `null`_ |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`OrderDebugResponse`](#orderdebugresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/order_quote`

Dry-run pricing helper that estimates the outcome of a prospective order without placing it, returning projected fill price and amount, fees, pre/post initial margin, realized PnL, resulting order status and (where relevant) liquidation price and max tradable amount. All monetary values are returned as decimal strings. The private variant requires account-level authentication.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`OrderQuoteRequest`](#orderquoterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes | Order direction |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes | Instrument name |
| `is_atomic_signing` | `boolean` | No | _default: `false`_ |
| `label` | `string` | No | _default: `""`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` | No | _default: `false`_ |
| `nonce` | `string` | Yes | Nonce. |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` | No | _default: `false`_ |
| `referral_code` | `string` | No | _default: `""`_ |
| `reject_post_only` | `boolean` | No | _default: `true`_ |
| `reject_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |
| `signature` | `string` | Yes | Ethereum signature of the order. |
| `signature_expiry_sec` | `integer` (int64) | Yes | Signature expiry (unix seconds). |
| `signer` | `string` | Yes | Owner wallet or session key that signed the order. |
| `subaccount_id` | `integer` (int64) | Yes | Subaccount ID |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No |  |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No |  |

#### Responses

- **`200`** — Success: [`OrderQuoteResponse`](#orderquoteresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/replace`

Atomically cancels a resting order (identified by order_id_to_cancel or nonce_to_cancel) and submits a replacement order in a single request. The payload is a full new-order specification plus the cancel target and an optional expected_filled_amount guard. Requires a signed order payload and Orderbook trade scope; returns both the cancelled and the newly created order.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`ReplaceOrderRequest`](#replaceorderrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `algo_duration_sec` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_num_slices` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_type` | [`AlgoType`](#algotype) \| `null` | No | _default: `null`_ |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` \| `null` | No | _default: `null`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_filled_amount` | `string` (decimal) \| `null` | No | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted<br>_default: `null`_ |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes |  |
| `is_atomic_signing` | `boolean` \| `null` | No | _default: `null`_ |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string (e.g. `"3100.5"`) or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` \| `null` | No | Tags the order for market maker protection. Only tagged orders are cancelled by cancel on disconnect.<br>_default: `null`_ |
| `nonce` | `string` | Yes |  |
| `nonce_to_cancel` | `string` \| `null` | No | _default: `null`_ |
| `order_id_to_cancel` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` \| `null` | No | _default: `null`_ |
| `referral_code` | `string` \| `null` | No | _default: `null`_ |
| `reject_post_only` | `boolean` \| `null` | No | _default: `null`_ |
| `reject_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No | _default: `null`_ |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`ReplaceOrderResponse`](#replaceorderresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/order_quote`

Public dry-run variant of order_quote that estimates fill price, fees, margin impact, projected order status and realized PnL for a prospective order without placing it, returning all values as decimal strings. Unlike private/order_quote it bypasses session scope checks, so it can be used to preview costs without account authentication.

**Authentication:** Public (none required)

#### Request Body

Schema: [`OrderQuoteRequest`](#orderquoterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes | Order direction |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes | Instrument name |
| `is_atomic_signing` | `boolean` | No | _default: `false`_ |
| `label` | `string` | No | _default: `""`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` | No | _default: `false`_ |
| `nonce` | `string` | Yes | Nonce. |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` | No | _default: `false`_ |
| `referral_code` | `string` | No | _default: `""`_ |
| `reject_post_only` | `boolean` | No | _default: `true`_ |
| `reject_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |
| `signature` | `string` | Yes | Ethereum signature of the order. |
| `signature_expiry_sec` | `integer` (int64) | Yes | Signature expiry (unix seconds). |
| `signer` | `string` | Yes | Owner wallet or session key that signed the order. |
| `subaccount_id` | `integer` (int64) | Yes | Subaccount ID |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No |  |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No |  |

#### Responses

- **`200`** — Success: [`OrderQuoteResponse`](#orderquoteresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## RFQ

Request-for-quote: send RFQs, quote, and execute block trades.

### `POST /private/accept_block_proposal`

Accepts a block proposal and executes its block trade at once. The caller signs the taker side of private/execute_block_trade for its own subaccount, over the legs and prices of the proposal, in the opposite direction to the proposal's direction. Send proposal_id with the signed fields subaccount_id, nonce, signer, max_fee, signature_expiry_sec and signature. The params have no legs or direction: the exchange uses those of the proposal, so a side signed over other terms fails the signature check. The first valid accept wins. The block trade executes at the prices of the proposal, with no broker fee. Returns the proposal with status executed and its block_trade_id. A failed accept leaves the proposal open, unless the maker side can no longer execute. The proposal is then cancelled, and the accept fails with block_proposal_not_open (11118). The error of a failed accept has no details, so it shows nothing about the maker. The caller can check its own side with private/verify_block_trade. If the outcome of the block trade is not known, the proposal stays executing until it expires, and private/get_block_trades shows whether the block trade executed. Fails with block_proposal_not_found (11117) if no proposal has that id, or if the proposal has a recipient_wallet that is not the caller's wallet. Fails with block_proposal_not_open (11118) if the proposal is not open: it executed, was cancelled or declined, expired, or another accept is in progress. Fails with block_trade_same_owner (11115) if the caller's wallet made the proposal, and with block_trade_outside_price_band (11123) if the total cost is now outside the price band. Requires the block_trade off-chain scope. A session key that signs the side needs block_trade and an RFQ trade scope for every instrument in the legs.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`AcceptBlockProposalRequest`](#acceptblockproposalrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `max_fee` | `string` (decimal) | Yes | Highest total fee this side pays, in USD. |
| `nonce` | `string` | Yes |  |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`BlockProposalResultPublic`](#blockproposalresultpublic)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_batch_quotes`

Cancels all open quotes on a subaccount that match the supplied filters (any combination of quote_id, rfq_id, label, and nonce, applied together) in a single atomic operation. Omitting the optional filters targets all of the subaccount's open quotes. Returns the list of cancelled quote ids. Requires an RFQ trade scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelBatchQuotesRequest`](#cancelbatchquotesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `nonce` | `string` \| `null` | No | _default: `null`_ |
| `quote_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `rfq_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`CancelBatchResult`](#cancelbatchresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_batch_rfqs`

Cancels all open RFQs on a subaccount that match the supplied filters (any combination of rfq_id, label, and nonce, applied together), cascade-cancelling their quotes. Omitting the optional filters targets all of the subaccount's open RFQs. Returns the set of cancelled RFQs. Requires an RFQ trade scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelBatchRfqsRequest`](#cancelbatchrfqsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `nonce` | `string` \| `null` | No | _default: `null`_ |
| `rfq_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`CancelBatchRfqsResponse`](#cancelbatchrfqsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_block_proposal`

Ends an open block proposal and returns it. When the maker calls it, the status becomes cancelled. When the recipient_wallet of the proposal calls it, the status becomes declined. Only an open proposal can be cancelled or declined. After a successful call, the proposal can never execute. Fails with block_proposal_not_found (11117) if no proposal has that id, or if the caller is neither its maker nor its recipient. Fails with block_proposal_not_open (11118) if the proposal is not open, for example because it has executed or an accept is in progress. Requires the block_trade off-chain scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelBlockProposalRequest`](#cancelblockproposalrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `wallet` | [`Address`](#address) | Yes | The session's wallet: the maker or the recipient of the proposal. |

#### Responses

- **`200`** — Success: [`BlockProposalPrivateResponse`](#blockproposalprivateresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_quote`

Cancels one open quote owned by the subaccount, identified by quote_id (optionally further constrained by rfq_id, label, or nonce). Returns the cancelled quote, or a quote-not-found error if it does not exist or is no longer open. Requires an RFQ trade scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelQuoteRequest`](#cancelquoterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `nonce` | `string` \| `null` | No | _default: `null`_ |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `rfq_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`Quote`](#quote)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/cancel_rfq`

Cancels one open RFQ owned by the given subaccount and cascade-cancels any quotes makers have submitted against it, notifying those makers. Identify the RFQ by its rfq_id. Returns "ok" on success. Requires an RFQ trade scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelRfqRequest`](#cancelrfqrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`CancelRfqResponse`](#cancelrfqresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/execute_block_trade`

Settles a block trade: a multi-leg trade that two parties agree off the platform, directly or through a broker. Each party signs its own side. The maker side signs the same payload as an RFQ quote and the taker side signs the same payload as an RFQ execution, over the same priced legs. Anyone who holds both signed sides can submit them, and the submitter needs no access to either subaccount. A submitter can add a broker fee to each side with extra_fee and referral_code, up to that side's signed max_fee. The trade settles at the signed prices in one atomic step. The total cost must be inside the currency's RFQ price band for both sides, as within_price_band in private/simulate_block_trade and private/verify_block_trade reports. Each leg must be at least 100 times its instrument's minimum_amount. Returns the block_trade_id and the trades of each side. Fails with block_trade_outside_price_band (11123) if the total cost is outside the band, with block_trades_not_available_for_currency (11124) if the currency has no band, and with invalid_amount (11012) if a leg is too small. Requires the block_trade off-chain scope; RFQ scopes do not cover block trades. A session key that signs a side needs block_trade and an RFQ trade scope for every instrument in the legs, or fails with unauthorized_key_scope (14031).

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`ExecuteBlockTradeRequest`](#executeblocktraderequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `maker_params` | [`SignedBlockTradeSideRequest`](#signedblocktradesiderequest) | Yes |  |
| `taker_params` | [`SignedBlockTradeSideRequest`](#signedblocktradesiderequest) | Yes |  |

#### Responses

- **`200`** — Success: [`BlockTradeExecuteResponse`](#blocktradeexecuteresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/execute_quote`

Taker-side call that accepts a specific maker quote and settles the trade atomically. You reference the rfq_id and quote_id and supply the taker's priced legs, direction, max fee, and EIP-712 signature (signer, signature, nonce, expiry), with an optional taker-protection flag. It does not check the RFQ's max_total_cost or min_total_cost. The signature is verified and the taker fill, maker quote, and RFQ are updated together in one atomic step. Requires trade scope for every instrument in the legs.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`ExecuteQuoteRequest`](#executequoterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `enable_taker_protection` | `boolean` | No | If true, reject the execution with `QuoteTakerCostTooHigh` when the orderbook fills the same legs at a lower total cost. The check is skipped when the orderbook cannot fill every leg in full. The RFQ's `max_total_cost` and `min_total_cost` are not checked here.<br>_default: `false`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nonce` | `string` | Yes |  |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `referral_code` | `string` | No | _default: `""`_ |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`QuoteExecuteResponse`](#quoteexecuteresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_block_proposals`

Returns the block proposals that the wallet made or received as recipient_wallet: the open ones and those that ended recently, most recently updated first. Each proposal shows maker_wallet, recipient_wallet, the maker's direction and the priced legs. The taker trades the opposite direction. status is open, executing (an accept is in progress), executed (block_trade_id identifies the block trade), cancelled (by the maker), declined (by the recipient) or expired. A proposal can be accepted until expires_at_sec (UTC seconds). Requires the block_trade off-chain scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetBlockProposalsRequest`](#getblockproposalsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes | The session's wallet. |

#### Responses

- **`200`** — Success: [`BlockProposalGetResponse`](#blockproposalgetresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_block_trade`

Returns the caller's side of one block trade, by block_trade_id, for a wallet or one of its subaccounts: the block's time, the caller's liquidity role and the caller's trades, one per leg, in the private/get_trade_history shape with their batch status and tx_hash. Fails with a block-trade-not-found error if no trade of the wallet or subaccount has that id. A session key restricted to some subaccounts sees only their blocks.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetBlockTradeRequest`](#getblocktraderequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) | Yes | The `block_trade_id` of the block's trades. |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`BlockTradeHistoryResponse`](#blocktradehistoryresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_block_trades`

Returns a paginated history of the caller's block trades for a wallet or one of its subaccounts, newest first. Pages count blocks, not trades. Each block has its time, the caller's liquidity role and the caller's trades, one per leg, in the private/get_trade_history shape. Optional filters: a time window, an instrument name and a direction. A block matches the instrument filter if it has a trade in that instrument, and the direction filter if any of the caller's trades has that direction. A matching block returns all of its trades. A session key restricted to some subaccounts sees only their blocks.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetBlockTradesRequest`](#getblocktradesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) \| `null` | No | Returns the blocks in which any of the caller's trades has this direction.<br>_default: `null`_ |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | Returns the blocks with a trade in this instrument.<br>_default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`PaginatedBlockTradesResult`](#paginatedblocktradesresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_maker_rfq_history`

Maker-side history of RFQs the subaccount was eligible to quote, i.e. RFQs open to all makers or naming the maker's wallet as a counterparty, including ones the maker never quoted. Returns filled, cancelled and expired RFQs only; use private/poll_rfqs for open ones. Supports filtering by rfq_id, status, an originating RFQ subaccount, and an RFQ creation-time window, with pagination. Without from_timestamp, the window covers the 30 days before to_timestamp (or before now). Newest RFQs first. Returns the same public RFQ view as private/poll_rfqs, with fill rates unset. An RFQ appears here a few seconds after it leaves private/poll_rfqs.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetMakerRfqHistoryRequest`](#getmakerrfqhistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) \| `null` | No | Start of the RFQ creation-time window, in ms. Defaults to 30 days before the earlier of `to_timestamp` and now.<br>_default: `null`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_subaccount_id` | `integer` (int64) \| `null` | No | Only RFQs sent from this taker subaccount.<br>_default: `null`_ |
| `status` | [`RFQStatus`](#rfqstatus) \| `null` | No | `filled`, `cancelled` or `expired`. Omit for all three.<br>_default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | End of the RFQ creation-time window, in ms.<br>_default: `9223372036854775807`_ |

#### Responses

- **`200`** — Success: [`RFQPollResponse`](#rfqpollresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_quotes`

Returns a paginated, merged view of a subaccount's quotes, combining currently open quotes with the archived history of filled, cancelled, and expired ones. Supports filtering by quote_id, rfq_id, status, and a from/to timestamp window, with page and page_size controls. Each entry includes priced legs, direction, fees, liquidity role, and fill percentage.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetQuotesRequest`](#getquotesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `quote_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

#### Responses

- **`200`** — Success: [`QuoteGetResponse`](#quotegetresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_rfqs`

Returns a paginated, merged view of a subaccount's RFQs, combining currently open RFQs with the archived history of filled, cancelled, and expired ones. Supports filtering by rfq_id, status, and a from/to timestamp window, with page and page_size controls. Each entry includes legs, status, timestamps, cost bounds, and fill percentage.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetRfqsRequest`](#getrfqsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

#### Responses

- **`200`** — Success: [`RFQGetResponse`](#rfqgetresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/invalidate_block_trade_signature`

Invalidates a signed block-trade side of the given subaccount, identified by its nonce, so that private/execute_block_trade rejects it. The nonce can be at most one hour ahead of the server clock. Fails with a non-unique-nonce error if the side has already executed or its execution is in progress. Returns "ok" on success. Requires the block_trade off-chain scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`InvalidateBlockTradeSignatureRequest`](#invalidateblocktradesignaturerequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes | The `nonce` of the signed side. |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount of the signed side.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`InvalidateBlockTradeSignatureResponse`](#invalidateblocktradesignatureresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/poll_quotes`

Taker-side call that lists the maker quotes received against RFQs owned by the subaccount. Supports filtering by quote_id, rfq_id, status, and a timestamp window, with pagination. Returns public quote views (including the maker's wallet) without any signing material.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PollQuotesRequest`](#pollquotesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `quote_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

#### Responses

- **`200`** — Success: [`QuotePollResponse`](#quotepollresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/poll_rfqs`

Maker-side call that lists the RFQs a subaccount is eligible to quote, i.e. RFQs that are open to all makers or that name the maker's wallet as a counterparty. Supports filtering by rfq_id, status, an originating RFQ subaccount, and a timestamp window, with pagination. Returns public RFQ views without taker-private signing material.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PollRfqsRequest`](#pollrfqsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

#### Responses

- **`200`** — Success: [`RFQPollResponse`](#rfqpollresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/replace_quote`

Maker-side call that atomically cancels an existing quote and submits a new signed quote for the same RFQ in one operation. You provide the new priced legs, direction, max fee, and EIP-712 signature, plus the quote to cancel (by quote_id or nonce_to_cancel). Returns the cancellation result together with the newly created quote. Requires trade scope for every instrument quoted.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`ReplaceQuoteRequest`](#replacequoterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | No | _default: `false`_ |
| `nonce` | `string` | Yes |  |
| `nonce_to_cancel` | `string` \| `null` | No | _default: `null`_ |
| `quote_id_to_cancel` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `referral_code` | `string` | No | _default: `""`_ |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`QuoteReplaceResponse`](#quotereplaceresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/rfq_get_best_quote`

Taker-side dry run that evaluates a prospective RFQ (its legs and intended direction) without creating anything. Returns the best available maker quote if one exists. It returns no quote when the best quote breaks the RFQ's max_total_cost or min_total_cost. The response also includes the expected fee, validity, projected liquidation prices, and realized-PnL estimate for taking it.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`RfqGetBestQuoteRequest`](#rfqgetbestquoterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | No | _default: `"buy"`_ |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `legs` | array<[`LegUnpricedParams`](#legunpricedparams)> | No | _default: `[]`_ |
| `rfq_id` | `string` (uuid) \| `null` | No | RFQ ID to get best quote for.<br>If not provided, will return estimates based on mark prices.<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`RfqGetBestQuoteResponse`](#rfqgetbestquoteresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/send_block_proposal`

Posts the caller's signed maker side of a block trade as a block proposal, for a taker to accept with private/accept_block_proposal. The side is signed as the maker side of private/execute_block_trade. The exchange keeps the signature, and no other user can see it. With recipient_wallet, only that wallet can see and accept the proposal. With listed true, the proposal is on the public list that public/get_block_proposals returns, and anyone can accept it. With neither, anyone who has the proposal_id can read and accept the proposal, so share the id only with the intended counterparty. A listed proposal cannot have a recipient_wallet. The proposal can be accepted while the signed side can execute: until 60 seconds before its signature_expiry_sec, or 59 minutes after its nonce time, whichever is first. The response gives that time as expires_at_sec. So the signed signature_expiry_sec sets how long the proposal stays open. A proposal must stay open for at least 60 seconds, or the call fails with invalid_params (-32602). The side must pass the checks that private/verify_block_trade makes for a maker side, except that its nonce time can be up to 59 minutes old. Its total cost must be inside the currency's RFQ price band. A proposal trades with no broker fee. A wallet can have a limited number of open proposals. Returns the proposal with its proposal_id. Its maker and its recipient also receive it on the `{wallet}.block_proposals` channel. Fails with block_trade_outside_price_band (11123) if the total cost is outside the band, with block_trades_not_available_for_currency (11124) if the currency has no band, with insufficient_funds (11000) if the side does not have enough margin, with block_trade_same_owner (11115) if recipient_wallet is the caller's wallet, with non_unique_nonce (11017) if an open proposal already uses the nonce, and with rate_limit_exceeded (-32000) if the wallet has too many open proposals. Requires the block_trade off-chain scope. A session key that signs the side needs block_trade and an RFQ trade scope for every instrument in the legs.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SendBlockProposalRequest`](#sendblockproposalrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `listed` | `boolean` | No | Whether the proposal is on the public list.<br>_default: `false`_ |
| `max_fee` | `string` (decimal) | Yes | Highest total fee this side pays, in USD. |
| `nonce` | `string` | Yes |  |
| `recipient_wallet` | [`Address`](#address) \| `null` | No | The only wallet that can see and accept the proposal. Not allowed with `listed`. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`BlockProposalPrivateResponse`](#blockproposalprivateresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/send_quote`

Maker-side call that submits a priced, signed quote in response to an existing RFQ. You provide the priced legs, direction, max fee, an EIP-712 signature (signer, signature, nonce, expiry), and optional label or MMP flag. The quote's signature is verified and validated against the referenced RFQ before it is stored. Returns the created quote. Requires trade scope for every instrument quoted.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SendQuoteRequest`](#sendquoterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | No | _default: `false`_ |
| `nonce` | `string` | Yes |  |
| `referral_code` | `string` | No | _default: `""`_ |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`Quote`](#quote)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/send_rfq`

Taker-side call that opens a new RFQ for a multi-leg structure on a subaccount, inviting makers to quote it. You supply the legs (instrument, amount, and direction per leg) plus optional min/max total cost limits that filter only the best quote, a partial-fill step, a label, and a list of specific counterparties to restrict who can see it. Returns the created RFQ including its assigned id and validity window. Requires trade scope for every instrument in the legs.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SendRfqRequest`](#sendrfqrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `counterparties` | array<`string`> \| `null` | No | _default: `null`_ |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`LegUnpricedParams`](#legunpricedparams)> | Yes |  |
| `max_total_cost` | `string` (decimal) \| `null` | No | Highest total cost you accept when you execute as buyer (`direction: buy`). Optional decimal string (e.g. `"500"`) or JSON number.<br>Total cost is in USD for the full RFQ size, from your side of the trade. A positive cost means you pay. A negative cost means you receive.<br>`private/rfq_get_best_quote` and the `{subaccount_id}.best.quotes` channel skip quotes above this value. This is a quote filter only. `private/execute_quote` does not check it, and `private/poll_quotes` returns all quotes. Makers do not see this value.<br>_default: `null`_ |
| `min_total_cost` | `string` (decimal) \| `null` | No | Highest total cost you accept when you execute as seller (`direction: sell`). Optional decimal string (e.g. `"-180"`) or JSON number.<br>It uses the same sign as `max_total_cost`, so a sale that pays you has a negative cost. To set the smallest amount you will receive, send that amount as a negative number. For example, `-180` skips quotes that pay you less than 180. A positive value such as `180` skips only quotes that cost you more than 180.<br>It applies in the same places as `max_total_cost`. `private/execute_quote` does not check it. Makers do not see this value.<br>_default: `null`_ |
| `partial_fill_step` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"1"`_ |
| `referral_code` | `string` | No | _default: `""`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`Rfq`](#rfq)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/simulate_block_trade`

Estimates one side of a block trade for the caller's subaccount before it is signed. Takes the side's direction, the agreed priced legs and an optional extra_fee. Returns the total fee the side would pay, extra_fee included, its initial margin before and after the trade, and within_price_band, which is whether the total cost is inside the currency's RFQ price band for both sides, or null if the currency has no band. Also returns price_band_min_total_cost and price_band_max_total_cost, the lowest and highest total cost at which this side is inside the band. Fails with invalid_amount (11012) if a leg is smaller than 100 times its instrument's minimum_amount. A side without enough margin returns is_valid false and the reason, not an error. Requires the block_trade off-chain scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SimulateBlockTradeRequest`](#simulateblocktraderequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes | This side's direction. The taker side trades opposite the maker side. |
| `extra_fee` | `string` (decimal) | No | Broker fee for this side, in USD.<br>_default: `"0"`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes | The agreed priced legs, the same on both sides. |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`BlockTradeSideCheckResponse`](#blocktradesidecheckresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/verify_block_trade`

Checks one signed side of a block trade for the caller's subaccount, as private/execute_block_trade would check it now: its signature, nonce and signature lifetime. Takes the signed side in the private/execute_block_trade shape and its role, maker or taker. Returns the total fee the side would pay, its initial margin before and after the trade, expires_at_sec, the last second at which the side can execute, and within_price_band, which is whether the total cost is inside the currency's RFQ price band for both sides, or null if the currency has no band. Also returns price_band_min_total_cost and price_band_max_total_cost, the lowest and highest total cost at which this side is inside the band. Fails with invalid_amount (11012) if a leg is smaller than 100 times its instrument's minimum_amount. A side without enough margin returns is_valid false and the reason, not an error. The side stays usable. Requires the block_trade off-chain scope.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`VerifyBlockTradeRequest`](#verifyblocktraderequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | No | Broker fee for this side, in USD, paid to the owner of `referral_code`. It is not signed. The side's `max_fee` caps the total fee.<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Highest total fee this side pays, in USD, including `extra_fee`. |
| `nonce` | `string` | Yes |  |
| `referral_code` | `string` | No | _default: `""`_ |
| `role` | [`LiquidityRole`](#liquidityrole) | Yes | The payload this side signed: `maker` (a quote) or `taker` (an execution). |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`BlockTradeSideCheckResponse`](#blocktradesidecheckresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/execute_quote_debug`

Public signing-preview helper that returns the taker's EIP-712 encoding artifacts (encoded data and hashes) plus the maker-side encoded legs and legs hash for a quote execution a client is about to sign. It does not verify signatures, persist anything, or execute the trade; use it to construct and check the exact payload before calling private/execute_quote.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicExecuteQuoteDebugRequest`](#publicexecutequotedebugrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nonce` | `string` | Yes |  |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`QuoteExecuteDebugResult`](#quoteexecutedebugresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_block_proposal`

Returns one block proposal by its proposal_id, listed or not, in the public/get_block_proposals shape. It never shows a wallet, a subaccount or a signature. A proposal stays readable for some time after it ends, with its final status. A proposal with a recipient_wallet is not returned: its maker and its recipient read it with private/get_block_proposals. Fails with block_proposal_not_found (11117) if no proposal has that id, or if the proposal has a recipient_wallet.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicGetBlockProposalRequest`](#publicgetblockproposalrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |

#### Responses

- **`200`** — Success: [`BlockProposalResultPublic`](#blockproposalresultpublic)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_block_proposals`

Returns the listed block proposals: those that have not ended, then those that ended recently. Each group has the most recently updated first. Pass currency to return the proposals of one currency. Each proposal shows the maker's direction, the priced legs, its status and expires_at_sec. It never shows a wallet, a subaccount or a signature. Accept an open proposal with private/accept_block_proposal.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicGetBlockProposalsRequest`](#publicgetblockproposalsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | Returns only the proposals of this currency (e.g. `ETH`). |

#### Responses

- **`200`** — Success: [`BlockProposalGetPublicResponse`](#blockproposalgetpublicresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/send_quote_debug`

Public signing-preview helper that returns the EIP-712 encoding artifacts (encoded data, its hash, the action hash, and the typed-data hash) for a maker quote a client is about to sign. It does not verify signatures, persist anything, or place a quote; use it to construct and check the exact payload to sign before calling private/send_quote.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicSendQuoteDebugRequest`](#publicsendquotedebugrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nonce` | `string` | Yes |  |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`QuoteSendDebugResult`](#quotesenddebugresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Liquidations

Open a Dutch auction against a breaching subaccount, quote the auctions running right now, bid on them, and review past ones.

### `POST /private/liquidate`

Bids on an open liquidation auction. Names the bidder's own subaccount, the account being auctioned, the fraction of it to absorb as a whole percent (a multiple of 0.01), and a signed limit price. The limit is compared against the discounted price of the whole remaining account — the quote's estimated_bid_price — not against the cash the bid actually moves, and it is negative for an insolvent auction where the security module pays the bidder. The realized fill is capped at the auction's current maximum proportion, so it can land below the requested percent. Quote the auction first with public/get_live_auctions or the auctions.watch channel: both the price and the fraction on offer move with wall-clock and with the account's mark.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PrivateLiquidateRequest`](#privateliquidaterequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `liquidate_subaccount_id` | `integer` (uint64) | Yes | Subaccount being liquidated.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `percent_of_acc` | `string` (decimal) | Yes | Fraction of the account to liquidate (`"1.0"` = 100%), decimal string or JSON number. Must be a whole percent, i.e. a multiple of `"0.01"`. |
| `price_limit` | `string` (decimal) | Yes | Max total cash paid for the filled portion; negative is a minimum payout in insolvent auctions. `"0"` opts out. Decimal string or JSON number. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | Bidder subaccount.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PrivateLiquidateResponse`](#privateliquidateresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_liquidation_history`

Returns a paginated history of liquidation auctions, newest first, for a single subaccount or across all of them, optionally bounded by a start/end timestamp window over the auction start. Each entry gives the auctioned subaccount, whether the auction was solvent or insolvent, the fee charged at start, the start and end timestamps, and the bids that filled it with the fraction of the account each absorbed and the cash it moved.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetLiquidationHistoryRequest`](#getliquidationhistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded).<br>_default: `null`, min: `0.0`_ |
| `page` | `integer` (uint32) \| `null` | No | Page number, 1-based (default 1).<br>_default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | Results per page (default 100, max 1000).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |

#### Responses

- **`200`** — Success: [`LiquidationHistoryResult`](#liquidationhistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_live_auctions`

Returns every liquidation auction open right now, each priced for a maximal bid at the moment of the response: the cash a bid would cost, the largest fraction of the account it could take, the account's mark-to-market value, the expected discount profit, and the balances on offer. Takes no parameters. This is the polling counterpart to the auctions.watch channel and carries the same values; both a solvent auction's price and the fraction on offer move with wall-clock and with the account's mark, so a quote is only good for the instant it was taken.

**Authentication:** Public (none required)

#### Request Body

Schema: [`EmptyRequest`](#emptyrequest)

#### Responses

- **`200`** — Success: [`PublicGetLiveAuctionsResponse`](#publicgetliveauctionsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/margin_watch`

Calculates the mark-to-market value and initial/maintenance margin for a given subaccount, with per-position and per-collateral breakdowns, computed from live feed data at request time. Margins use the subaccount's manager's params. Set is_delayed_liquidation to get them under the subaccount's delayed-liquidation override instead; the request is rejected for a subaccount without one. has_delayed_liquidation reports whether the subaccount has one. A maintenance margin below zero means the subaccount is flagged for liquidation.

**Authentication:** Public (none required)

#### Request Body

Schema: [`MarginWatchRequest`](#marginwatchrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `is_delayed_liquidation` | `boolean` | No | `true` returns margins under the subaccount's delayed-liquidation override. Rejected for a subaccount without one.<br>_default: `false`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PublicMarginWatchResponse`](#publicmarginwatchresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Vault Shareholders

Deposit into and withdraw from vaults, and track shares, requests, and performance.

### `POST /private/cancel_all_vault_requests`

Submits a signed cancel action that drains all of the caller's pending deposit and withdraw requests for a given vault and posts the corresponding on-chain operation. Input is the vault subaccount; any subaccount the caller owns may sign. Requires the user-cancel permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CancelVaultRequestRequest`](#cancelvaultrequestrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultCancelResponse`](#vaultcancelresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_live_vault_requests`

Returns the caller's currently-pending vault deposit and withdraw requests, read live from the vault queue. Not paginated (the live queue is bounded); settled and terminal history is served by get_vault_request_history. The wallet parameter must match the authenticated connection.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetLiveVaultRequestsRequest`](#getlivevaultrequestsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

#### Responses

- **`200`** — Success: [`MultipleVaultRequestsResponse`](#multiplevaultrequestsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_shareholder_vaults`

Returns the subaccount ids of the vaults in which the given wallet holds shares. The wallet parameter must match the authenticated connection. Read-only.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetShareholderVaultsRequest`](#getshareholdervaultsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

#### Responses

- **`200`** — Success: [`VaultIdsResponse`](#vaultidsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_vault_request_history`

Returns the caller's full vault action history (deposits, withdrawals, force-withdrawals, and cancels) across every status — enqueued, requested, applied, cancelled, rejected, or expired — with one row per action at its latest state. Paginated by page and page_size; monetary amounts, prices, and share counts are decimal strings. The wallet parameter must match the authenticated connection.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetVaultRequestHistoryRequest`](#getvaultrequesthistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

#### Responses

- **`200`** — Success: [`PaginatedVaultRequestHistory`](#paginatedvaultrequesthistory)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_vault_shares`

Returns the caller's share balance for every vault it holds shares in, each paired with the full enriched vault row (the same shape as public/get_vault). The wallet parameter must match the authenticated connection. Read-only.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetVaultSharesRequest`](#getvaultsharesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

#### Responses

- **`200`** — Success: [`VaultSharesResponse`](#vaultsharesresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/request_vault_deposit`

Submits a signed deposit action from the user's source subaccount and enqueues it in the vault's pending-deposit queue for the curator to settle. Inputs are the target vault subaccount, the deposit asset, and the amount as a decimal string. Returns an acknowledgement with the queued request; requires the user-deposit permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`RequestVaultDepositRequest`](#requestvaultdepositrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Deposit amount in the vault's deposit asset, as a decimal string (e.g. `"1"`). |
| `deposit_spot_asset` | [`Address`](#address) | Yes |  |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultRequestAckResponse`](#vaultrequestackresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/request_vault_withdraw`

Submits a signed withdraw action that enqueues a request to burn a given number of vault shares and redeem the proceeds to the user's subaccount. Inputs are the vault subaccount and the share quantity to burn (decimal string). Returns an acknowledgement with the queued request; requires the user-withdraw permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`RequestVaultWithdrawRequest`](#requestvaultwithdrawrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `shares_to_burn` | `string` (decimal) | Yes | Number of vault shares to burn, as a decimal string. |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultRequestAckResponse`](#vaultrequestackresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_vault`

Returns the full vault record — on-chain state plus curator metadata — for one vault subaccount id. Unauthenticated and read-only.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetVaultRequest`](#getvaultrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`Vault`](#vault)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_vault_action_history`

Returns a vault's finalized deposit, withdrawal, fee-accrual, and cancel events — including NAV, share price, high-water mark, and the fee-share split across management, performance, curator, and protocol — at the vault level (per-holder position details are omitted). Inputs are the vault subaccount, an optional event_type filter, and pagination. Amounts and prices are decimal strings. Unauthenticated.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetVaultActionHistoryRequest`](#getvaultactionhistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `event_type` | `string` \| `null` | No | Optional: "vault_deposit" \| "vault_withdraw" \| "vault_fee_accrual".<br>_default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PaginatedVaultActionHistory`](#paginatedvaultactionhistory)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_vault_performance_history`

Returns a time series of a vault's mark-to-market performance (NAV, share price, total and curator shares, high-water mark, optional benchmark) sampled hourly and downsampled to the requested resolution (1h, 8h, 24h, or 1wk). Supports optional from/to unix-second bounds and a limit (newest first, default 1000, capped at 10000). Values are decimal strings, with live prices nullable. Unauthenticated.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetVaultPerformanceHistoryRequest`](#getvaultperformancehistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from` | `integer` (int64) \| `null` | No | Optional inclusive lower bound (unix seconds).<br>_default: `null`_ |
| `limit` | `integer` (uint64) \| `null` | No | Max points to return, newest first (default 1000, capped at 10000).<br>_default: `null`, min: `0.0`_ |
| `resolution` | [`PerformanceResolution`](#performanceresolution) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to` | `integer` (int64) \| `null` | No | Optional exclusive upper bound (unix seconds).<br>_default: `null`_ |

#### Responses

- **`200`** — Success: [`VaultPerformanceHistoryResult`](#vaultperformancehistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_vaults`

Returns every vault in the system, each paired with its subaccount id, paginated by page and page_size. Unauthenticated and read-only.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetVaultsRequest`](#getvaultsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `page` | `integer` (uint) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint) | No | _default: `100`, min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultsResponse`](#vaultsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Vault Curators

Create and operate curated vaults: settle deposit and withdrawal requests, and manage vault metadata.

### `POST /private/burn_vault_shares`

Curator-only endpoint that settles a pending withdraw request by signing a burn approval at a quoted share price (USD per share). Takes the request id and the user's withdraw-action hash, burns the shares, and returns the settlement result. Requires the curator mint-and-burn permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`BurnSharesRequest`](#burnsharesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `request_id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |
| `share_price` | `string` (decimal) | Yes | Quoted share price in USD per share, as a decimal string (e.g. `"1"`). |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `withdraw_hash` | `string` | Yes | 0x-prefixed hex of the 32-byte user withdraw-action hash. |

#### Responses

- **`200`** — Success: [`VaultSettleResponse`](#vaultsettleresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/create_vault`

Registers a new vault on-chain from a signed action; the signing wallet becomes the vault's curator and seeds the initial deposit from its funding subaccount. Inputs set the deposit asset, initial deposit amount, initial share price, management/performance fee rates (in basis points), max slippage, redemption cooldown, an optional benchmark asset for the high-water mark, and the max sequencer fee authorized. Requires the vault curator-create permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`CreateVaultRequest`](#createvaultrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `benchmark_asset` | [`Address`](#address) \| `null` | No | Spot asset to denominate the high-water mark in. Omit (or null) for the feed-less USD default; set it to charge performance fees only on outperformance measured against that asset.<br>_default: `null`_ |
| `cooldown_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `deposit_spot_asset` | [`Address`](#address) | Yes |  |
| `initial_deposit` | `string` (decimal) | Yes | Initial deposit in the vault's deposit asset, as a USD decimal string (e.g. `"15000"`). |
| `initial_share_price_usd` | `string` (decimal) | Yes | Initial share price the vault is seeded at, in USD, as a decimal string (e.g. `"1"` or `"100"`). Must lie within the protocol's permitted range. |
| `management_fee_bps` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `manager_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`). |
| `max_slippage_bps` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `performance_fee_bps` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultCreateResponse`](#vaultcreateresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/force_burn`

Curator-signed endpoint that builds an on-chain action to forcibly redeem a given holder's entire share balance at the current mark-to-market share price. Inputs are the vault subaccount the curator signs on, the EIP-712 envelope (nonce, signer, signature, expiry), and the holder's wallet address. Requires the curator mint-and-burn permission; the protocol re-verifies the curator signature.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`ForceBurnRequest`](#forceburnrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `holder` | [`Address`](#address) | Yes | The shareholder being exited. |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultForceBurnResponse`](#vaultforceburnresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_curated_vaults`

Returns the subaccount ids of the vaults curated by the given wallet. The wallet parameter must match the authenticated connection. Read-only.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetCuratedVaultsRequest`](#getcuratedvaultsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The curator wallet (0x hex). |

#### Responses

- **`200`** — Success: [`VaultIdsResponse`](#vaultidsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_live_burn_requests`

Curator-only endpoint that returns a FIFO page of a vault's pending withdraw (burn) requests. Inputs are the vault subaccount and a page limit. Requires the curator mint-and-burn permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetLiveBurnRequestsRequest`](#getliveburnrequestsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `limit` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`MultipleVaultRequestsResponse`](#multiplevaultrequestsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_live_mint_requests`

Curator-only endpoint that returns a FIFO page of a vault's pending deposit (mint) requests. Inputs are the vault subaccount and a page limit. Requires the curator mint-and-burn permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetLiveMintRequestsRequest`](#getlivemintrequestsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `limit` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`MultipleVaultRequestsResponse`](#multiplevaultrequestsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/mint_vault_shares`

Curator-only endpoint that settles a pending deposit request by signing a mint approval at a quoted share price (USD per share). Takes the request id and the user's deposit-action hash, mints the corresponding shares, and returns the settlement result. Requires the curator mint-and-burn permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`MintSharesRequest`](#mintsharesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `deposit_hash` | `string` | Yes | 0x-prefixed hex of the 32-byte user deposit-action hash. |
| `nonce` | `string` | Yes |  |
| `request_id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |
| `share_price` | `string` (decimal) | Yes | Quoted share price in USD per share, as a decimal string (e.g. `"1.02"`). |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultSettleResponse`](#vaultsettleresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/reject_deposit_request`

Curator-only endpoint that removes a queued deposit request off-chain (no on-chain settlement), recording the rejection with an optional short reason. Takes the request id and returns an acknowledgement. Requires the curator mint-and-burn permission.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`RejectDepositRequestRequest`](#rejectdepositrequestrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `reason` | `string` \| `null` | No | Optional human-readable reason for the rejection.<br>_default: `null`_ |
| `request_id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The vault's subaccount ID; the caller must be the vault's curator.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`VaultRequestAckResponse`](#vaultrequestackresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/update_vault_info`

Applies an off-chain patch to a vault the caller curates, updating any of its display name, description, advisory mark-to-market cap (a USD decimal), or whitelist-only flag. Only the fields supplied are changed. The caller must own the vault's subaccount (i.e. be its curator); description length is capped.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`UpdateVaultInfoRequest`](#updatevaultinforequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `description` | `string` \| `null` | No | _default: `null`_ |
| `mtm_cap` | `string` (decimal) \| `null` | No | Advisory mark-to-market cap in USD, as a decimal string (e.g. `"1000"`). Send `null` to remove the cap; omit the field to leave it unchanged.<br>_default: `null`_ |
| `name` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | The vault's subaccount ID; the caller must be the vault's curator.<br>_min: `0.0`_ |
| `whitelist_only` | `boolean` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`OffchainAckResponse`](#offchainackresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## History

Per-account historical records: orders, trades, transfers, and settlements.

### `POST /private/get_deposit_history`

Returns settled deposits for a single subaccount or an entire wallet (specify exactly one), optionally bounded by a start/end timestamp window. Each entry reports the deposited amount as a decimal, the fee routed to the security module (the net credited amount is amount minus fee), and the resolved settlement batch and status. A deposit that could not reach its target is credited to the wallet's fallback subaccount instead: it reports `is_fallback: true` and the rejection that caused it in `fallback_error_code`, `fallback_error_message` and `fallback_error_data`.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetDepositHistoryRequest`](#getdeposithistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded / now).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`DepositHistoryResult`](#deposithistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_erc20_transfer_history`

Returns settled spot (ERC-20) transfers involving a single subaccount or an entire wallet (specify exactly one), optionally bounded by a start/end timestamp window. Each entry reports the transfer amount and fee as decimals along with direction — the sender sees the gross amount plus fee, the receiver sees the net credit — plus the resolved settlement batch and status.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetErc20TransferHistoryRequest`](#geterc20transferhistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded / now).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`TransferHistoryResult`](#transferhistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_funding_history`

Returns a paginated history of perpetual funding (settlement) events for a single subaccount or an entire wallet (specify exactly one), optionally bounded by a start/end timestamp window and filtered by perpetual instrument name. The response includes the funding events with their instrument name and settled amounts, plus pagination info with total count and page count.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetFundingHistoryRequest`](#getfundinghistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`PerpSettlementHistoryResponse`](#perpsettlementhistoryresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_interest_history`

Returns realized interest settlements per subaccount, for a single subaccount or an entire wallet (specify exactly one), optionally bounded by a start/end timestamp window. Each entry gives the asset the interest settled on and the settled interest as a decimal, where a negative value was paid (borrowed) and a positive value was received (supplied).

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetInterestHistoryRequest`](#getinteresthistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: now / unbounded).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`InterestHistoryResult`](#interesthistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_option_settlement_history`

Returns option settlement (expiry) events for a single subaccount or an entire wallet (specify exactly one). Each settlement includes the reconstructed option instrument name, the settled amount and value for that expired position, and the realized settlement PnL against the position's cost basis, with and without trading fees.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetOptionSettlementHistoryParams`](#getoptionsettlementhistoryparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`OptionSettlementHistoryResponse`](#optionsettlementhistoryresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_order_history`

Returns a paginated history of orders for a single subaccount or for an entire wallet (specify exactly one), optionally bounded by a from/to timestamp window. Only orders in a terminal state (filled, cancelled, expired) are recorded here, one record per order. Trigger and algo orders appear once they terminate, carrying their accumulated filled amount; while they are still live — including partially executed algo orders and trigger orders that have not yet fired — read them from get_trigger_orders and get_algo_orders instead. Each page includes the order records plus pagination info with the total count and number of pages.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetOrderHistoryRequest`](#getorderhistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`PaginatedOrdersResult`](#paginatedordersresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_trade_history`

Returns a paginated history of executed trades for a single subaccount or an entire wallet (specify exactly one), with optional filters for a time window, order id, instrument name, or quote id. The response includes the trade records and pagination info with total count and page count.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetTradeHistoryRequest`](#gettradehistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `order_id` | `string` \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `quote_id` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`PaginatedTradesResult`](#paginatedtradesresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/get_withdrawal_history`

Returns settled withdrawals for a single subaccount or an entire wallet (specify exactly one), optionally bounded by a start/end timestamp window. Each entry reports the withdrawn amount as a decimal, the fee routed to the security module (the net amount sent to the recipient is amount minus fee), and the resolved settlement batch and status.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetWithdrawalHistoryRequest`](#getwithdrawalhistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded / now).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`WithdrawalHistoryResult`](#withdrawalhistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Market Maker Protection

Configure, read, and reset market-maker protection.

### `POST /private/get_mmp_config`

Returns the market maker protection (MMP) settings for a subaccount, optionally filtered to a single currency. Each entry reports the amount and delta limits (as decimal strings), the rolling interval and freeze duration (in milliseconds), and the current freeze state, including whether MMP is currently frozen and the timestamp at which it unfreezes.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`MmpScopeRequest`](#mmpscoperequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: array<[`MmpConfigResult`](#mmpconfigresult)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/reset_mmp`

Clears an active market maker protection freeze and resets the rolling MMP window for a subaccount, optionally scoped to a single currency. Use this to resume quoting after MMP has frozen a subaccount. Requires a trading-scoped session key and returns "ok" on success.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`MmpScopeRequest`](#mmpscoperequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`ResetMmpResponse`](#resetmmpresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/set_mmp_config`

Creates or fully replaces the market maker protection settings for a subaccount and currency. Accepts an amount limit and delta limit (as decimals) plus the rolling interval and freeze duration in milliseconds; omitted limits default to zero. Requires a trading-scoped session key and echoes the applied configuration back.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`SetMmpConfigRequest`](#setmmpconfigrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `mmp_amount_limit` | `string` (decimal) | No | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `mmp_delta_limit` | `string` (decimal) | No | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `mmp_frozen_time` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `mmp_interval` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`SetMmpConfigResponse`](#setmmpconfigresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Transfers & Withdrawals

Move collateral between subaccounts, to other wallets, and on-chain.

### `POST /private/transfer_positions`

Atomically transfers one or more derivative positions between a maker and a taker subaccount using matched, signed transfer quotes. Each side supplies its subaccount, signer, nonce, signature, expiry, max fee, direction, and priced legs (instrument, amount, price); the two quotes must mirror each other. Requires a session key with transfer permission and returns the resulting operation details.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`TransferPositionsRequest`](#transferpositionsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `maker_params` | [`SignedTransferQuoteRequest`](#signedtransferquoterequest) | Yes |  |
| `taker_params` | [`SignedTransferQuoteRequest`](#signedtransferquoterequest) | Yes |  |
| `wallet` | [`Address`](#address) | Yes |  |

#### Responses

- **`200`** — Success: [`TransferPositionsResponse`](#transferpositionsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/transfer_positions_debug`

Takes the same params as private/transfer_positions and rebuilds both the maker and taker Actions without executing anything, returning for each side the EIP-712 encoded_data, encoded_data_hashed, action_hash, typed_data_hash, domain_separator, action_typehash, module, owner and expected_signer, plus the decoded action data (the maker's priced legs, and the taker's order_hash committing to them). Byte-compare these against your local computation to find why a signature is rejected. Requires a logged-in session; no transfer scope needed.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`TransferPositionsRequest`](#transferpositionsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `maker_params` | [`SignedTransferQuoteRequest`](#signedtransferquoterequest) | Yes |  |
| `taker_params` | [`SignedTransferQuoteRequest`](#signedtransferquoterequest) | Yes |  |
| `wallet` | [`Address`](#address) | Yes |  |

#### Responses

- **`200`** — Success: [`TransferPositionsDebugResponse`](#transferpositionsdebugresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/transfer_spot`

Submits a signed transfer of a single spot asset from one subaccount to another subaccount you own. You specify the source and destination subaccounts (or set new_subaccount_manager to create a new destination subaccount under a manager), the asset and its sub_id, the amount, a nonce, signer, signature with expiry, and the maximum USD sequencer fee. Requires a session key with a transfer permission and returns the operation id and uuid.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PrivateTransferSpotRequest`](#privatetransferspotrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Transfer amount in units of the asset, as a decimal string (e.g. `"1.5"`) or JSON number. |
| `asset_name` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `new_subaccount_manager` | `integer` (uint32) | Yes | Non-zero → create a new sender-owned subaccount under this manager id.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `sub_id` | `integer` (uint128) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to_subaccount_id` | `integer` (uint64) | Yes | Existing destination subaccount. Ignored when `new_subaccount_manager != 0`.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PrivateTransferSpotResponse`](#privatetransferspotresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/transfer_spot_debug`

Takes the same params as private/transfer_spot and rebuilds the transfer Action without executing anything, returning the EIP-712 encoded_data, encoded_data_hashed, action_hash, typed_data_hash, domain_separator, action_typehash, module, owner and expected_signer, plus the decoded transfer action data. Byte-compare these against your local computation to find why a signature is rejected. Requires a logged-in session; no transfer scope needed.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PrivateTransferSpotRequest`](#privatetransferspotrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Transfer amount in units of the asset, as a decimal string (e.g. `"1.5"`) or JSON number. |
| `asset_name` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `new_subaccount_manager` | `integer` (uint32) | Yes | Non-zero → create a new sender-owned subaccount under this manager id.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `sub_id` | `integer` (uint128) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to_subaccount_id` | `integer` (uint64) | Yes | Existing destination subaccount. Ignored when `new_subaccount_manager != 0`.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`TransferSpotDebugResponse`](#transferspotdebugresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/transfer_spot_external`

Submits a signed transfer of a single spot asset to a subaccount belonging to a different owner. Alongside the standard transfer fields (asset, sub_id, amount, nonce, signer, signature, expiry, max USD fee) you give the recipient's wallet address and either an existing destination subaccount or 0 to create a new one under new_subaccount_manager; the max fee must cover both the transfer and any subaccount-creation cost. Requires a session key permitted to transfer to a different owner and returns the operation id and uuid.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PrivateTransferSpotExternalRequest`](#privatetransferspotexternalrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Transfer amount in units of the asset, as a decimal string (e.g. `"1.5"`) or JSON number. |
| `asset_name` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. Must cover both the transfer fee and any subaccount-creation fee. |
| `new_subaccount_manager` | `integer` (uint32) | Yes | Manager id for the new subaccount when `to_subaccount_id == 0`.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `recipient_address` | `string` | Yes | Owner of the destination account/subaccount. Must not be the sender's own wallet; use `private/transfer_spot` for that. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `sub_id` | `integer` (uint128) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to_subaccount_id` | `integer` (uint64) | Yes | Recipient's existing destination subaccount. `0` → create a new subaccount for `recipient_address` under `new_subaccount_manager`.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PrivateTransferSpotExternalResponse`](#privatetransferspotexternalresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/transfer_spot_external_debug`

Takes the same params as private/transfer_spot_external and rebuilds the external transfer Action without executing anything, returning the EIP-712 encoded_data, encoded_data_hashed, action_hash, typed_data_hash, domain_separator, action_typehash, module, owner and expected_signer, plus the decoded transfer action data including the recipient address. Byte-compare these against your local computation to find why a signature is rejected. Requires a logged-in session; no transfer scope needed.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PrivateTransferSpotExternalRequest`](#privatetransferspotexternalrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Transfer amount in units of the asset, as a decimal string (e.g. `"1.5"`) or JSON number. |
| `asset_name` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. Must cover both the transfer fee and any subaccount-creation fee. |
| `new_subaccount_manager` | `integer` (uint32) | Yes | Manager id for the new subaccount when `to_subaccount_id == 0`.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `recipient_address` | `string` | Yes | Owner of the destination account/subaccount. Must not be the sender's own wallet; use `private/transfer_spot` for that. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `sub_id` | `integer` (uint128) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to_subaccount_id` | `integer` (uint64) | Yes | Recipient's existing destination subaccount. `0` → create a new subaccount for `recipient_address` under `new_subaccount_manager`.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`TransferSpotExternalDebugResponse`](#transferspotexternaldebugresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/update_whitelisted_recipients`

Adds and/or removes recipient wallet addresses on an account's transfer whitelist via a signed, wallet-level action. Provide the owner wallet, signer, nonce, signature with expiry, and the add and remove address lists. This is an owner-or-admin operation (session keys need the admin scope); it returns the operation id, uuid, and the full whitelist after the update is applied.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`UpdateWhitelistedRecipientsRequest`](#updatewhitelistedrecipientsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `add` | array<`string`> | Yes | Recipient wallet addresses to add to the whitelist. |
| `nonce` | `string` | Yes |  |
| `remove` | array<`string`> | Yes | Recipient wallet addresses to remove from the whitelist. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `wallet` | `string` | Yes | Wallet whose whitelist is being updated; becomes the action owner. |

#### Responses

- **`200`** — Success: [`UpdateWhitelistedRecipientsResponse`](#updatewhitelistedrecipientsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/update_whitelisted_recipients_debug`

Takes the same params as private/update_whitelisted_recipients and rebuilds the whitelist Action without executing anything, returning the EIP-712 encoded_data, encoded_data_hashed, action_hash, typed_data_hash, domain_separator, action_typehash, module, owner and expected_signer, plus the decoded add and remove address lists. Byte-compare these against your local computation to find why a signature is rejected. Requires a logged-in session.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`UpdateWhitelistedRecipientsRequest`](#updatewhitelistedrecipientsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `add` | array<`string`> | Yes | Recipient wallet addresses to add to the whitelist. |
| `nonce` | `string` | Yes |  |
| `remove` | array<`string`> | Yes | Recipient wallet addresses to remove from the whitelist. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `wallet` | `string` | Yes | Wallet whose whitelist is being updated; becomes the action owner. |

#### Responses

- **`200`** — Success: [`UpdateWhitelistedRecipientsDebugResponse`](#updatewhitelistedrecipientsdebugresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/withdraw`

Submits a signed request to withdraw a spot asset out of a subaccount. You provide the subaccount id, asset name, amount in underlying units, a nonce, the signer, an EIP-712 signature with its expiry, and the maximum sequencer fee (in USD) you authorise; setting force_batch controls whether the withdrawal is batched. Requires a session key with withdraw permission, and returns the accepted operation id and its uuid for tracking.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`PrivateWithdrawRequest`](#privatewithdrawrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount_in_underlying` | `string` | Yes |  |
| `asset_name` | `string` | Yes |  |
| `force_batch` | `boolean` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `nonce` | `string` | Yes |  |
| `recipient` | `string` \| `null` | No | L1 address the funds are paid out to. Defaults to the subaccount's owner wallet when omitted.<br>Owners and all-subaccount admin keys may withdraw to any recipient. All other session keys may only withdraw to: - owner wallet, or - address in `whitelisted_recipients`<br>_default: `null`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: [`PrivateWithdrawResponse`](#privatewithdrawresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/withdraw_debug`

Dry-run helper that returns the EIP-712 typed data and hashes that would be computed for the given withdrawal parameters, so clients can verify their own signing and hashing before submitting. Takes the same inputs as private/withdraw (subaccount, signer, nonce, amount, max fee, expiry, asset) but performs no state change and needs no signature.

**Authentication:** Public (none required)

#### Request Body

Schema: [`PublicWithdrawDebugRequest`](#publicwithdrawdebugrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount_in_underlying` | `string` | Yes |  |
| `asset_name` | `string` | Yes |  |
| `force_batch` | `boolean` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `nonce` | `string` | Yes |  |
| `recipient` | `string` \| `null` | No | L1 address the funds are paid out to. Defaults to the subaccount's owner wallet when omitted — matching what `private/withdraw` reconstructs.<br>_default: `null`_ |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Onchain Actions

L1 onchain actions submitted via OnchainActionManager: register deposit addresses, list pending deposits, and inspect onchain action history.

### `POST /private/get_withdraw_addresses`

Lists the account's withdraw addresses from private/register_withdraw_address: its EVM ones (their recipient is the wallet) and every withdraw address on its whitelisted_recipients. Each entry gives the destination chain id, the address kind (evm or solana), the recipient as registered and whether it is whitelisted, which session keys need before they can withdraw to it. A Solana address that was registered but never whitelisted is not listed.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetWithdrawAddressesParams`](#getwithdrawaddressesparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

#### Responses

- **`200`** — Success: [`GetWithdrawAddressesResult`](#getwithdrawaddressesresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/register_bridge_deposit`

Reports a bridge into one of the caller's deposit addresses the moment its source transaction is sent, so public/get_pending_deposits shows it as `bridging` at once with the expected amount, before the bridge's own API reports it. Rails: `lifi`, `layerzero` and `ccip`. Takes the rail, the source chain and transaction, the rail's transfer id (Li.Fi: the quote's transactionId, optional; LayerZero: the message guid; CCIP: the messageId), the deposit address, the source and delivered tokens and the expected amount. Idempotent per bridge. Display only: nothing is credited from it, and a registration its rail never confirms expires.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`RegisterBridgeDepositParams`](#registerbridgedepositparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `bridge_token` | `string` | Yes | The ERC20 the bridge delivers on the destination chain. |
| `bridge_token_decimals` | `integer` (uint8) | Yes | `bridge_token`'s decimals.<br>_min: `0.0`_ |
| `deposit_address` | `string` | Yes | One of the wallet's escrows, from `public/register_deposit_address`. |
| `expected_amount` | `string` | Yes | What will arrive, in `bridge_token`'s native units, as a decimal string (Li.Fi: `estimate.toAmount`; LayerZero: `amountReceivedLD`; CCIP: the amount sent). |
| `provider_transfer_id` | `string` \| `null` | No | The provider's own id for the transfer, kept if the source transaction is sped up or replaced. Li.Fi: the quote's `transactionId`, optional. LayerZero: the message `guid`; CCIP: the `messageId`. Both required.<br>_default: `null`_ |
| `rail` | `string` | Yes | Bridge protocol: `lifi`, `layerzero` or `ccip`. |
| `source_chain_id` | `integer` (uint64) | Yes | EVM chain the bridge was sent from.<br>_min: `0.0`_ |
| `source_token` | `string` | Yes | The ERC20 sent on the source chain; the zero address for the chain's gas token. |
| `source_tx_hash` | `string` | Yes | The bridge transaction on that chain. |
| `tool` | `string` \| `null` | No | The route the provider chose (Li.Fi: the quote's `tool`). Internal only.<br>_default: `null`_ |
| `wallet` | `string` | Yes | The session's wallet. |

#### Responses

- **`200`** — Success: [`PendingDepositBridgeOrigin`](#pendingdepositbridgeorigin)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /private/register_withdraw_address`

Returns the Ethereum withdraw address that forwards a withdrawal of a forwarded token to a recipient on its home chain, and records it so the forwarder watches it. Takes the wallet, the destination chain id (a key of the route file's withdraw_forwarding section; Solana is 101, devnet 103) and the recipient. On an EVM chain the recipient must be the account wallet; on Solana it must be a base58 wallet address, which is screened. Repeated calls return the same address; new registrations are rate limited per rolling window. Withdraw to the returned address with private/withdraw. Session keys without unbounded Admin scope must first add it with private/update_whitelisted_recipients.

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`RegisterWithdrawAddressParams`](#registerwithdrawaddressparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `chain_id` | `integer` (uint64) | Yes | Destination chain: a key of the route file's `withdraw_forwarding` section. Solana is 101 (devnet 103); every other chain is EVM.<br>_min: `0.0`_ |
| `recipient` | `string` | Yes | Destination address. On an EVM chain it must be `wallet`. On Solana, a base58 wallet address (not a token or program-derived account). |
| `wallet` | `string` | Yes | The account wallet. |

#### Responses

- **`200`** — Success: [`RegisterWithdrawAddressResult`](#registerwithdrawaddressresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_onchain_action_history`

Returns the lifecycle of onchain actions submitted via `OnchainActionManager.sol`. Public endpoint.

Onchain actions are either applied directly or with a `fallback` flag. Each onchain action is affected by the `fallback` flag uniquely:

- Deposits: sequencer moved the deposit into the `fallback_subaccount`
- SetSessionKey: no-op
- Admin actions: no-op

The onchain action can have several states:

- `applied`: action was successfully applied by the sequencer
- `applied_with_fallback`: action was applied by the sequencer with fallback=true
- `instant_fallback`: action failed its initial attempt, will be re-submitted with fallback=true
- `retry_then_fallback`: action failed its initial attempt, will be re-submitted with fallback=false until the retry budget is exceeded, then re-submitted with fallback=true
- `never_escalate`: action failed its initial attempt but will retry until successful, never with fallback=true

A failed attempt is recorded in `error_code`, `error_message` and `error_data`, and kept once the action is applied. `error_code` is a catalogued error code; `error_data` carries the specifics, and is null for an internal error.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetOnchainActionHistoryParams`](#getonchainactionhistoryparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_type` | `integer` (uint64) \| `null` | No | On-chain `actionType` id.<br>_default: `null`, min: `0.0`_ |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | L1 sender of the action (any hex casing).<br>_default: `null`_ |

#### Responses

- **`200`** — Success: [`GetOnchainActionHistoryResponse`](#getonchainactionhistoryresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_pending_deposits`

Returns deposits queued on L1 but not yet applied by the sequencer, indexed for a wallet and keyed by (tx_hash, log_index). Once a deposit is applied it moves to private/get_deposit_history; this endpoint covers the window in between. Public because a first-time depositor has no account (and thus no session key) until their deposit is applied. A deposit below the asset's minimum is donated to the security module and credits nothing: its entry reports `below_min_deposit: true`. A deposit address holding less than the minimum is not swept: its entries report status `below_min` until a later deposit brings the total over.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetPendingDepositsParams`](#getpendingdepositsparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | Wallet the pending deposits credit. |

#### Responses

- **`200`** — Success: [`GetPendingDepositsResult`](#getpendingdepositsresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/register_deposit_address`

A pre-requisite before using the `standard` deposit method as opposed to `direct` contract calls. Returns the deterministic on-chain deposit address for a wallet and records it so incoming deposits are watched and credited. Pass the wallet and optionally an existing subaccount id; when creating a new subaccount (subaccount omitted or 0) a non-zero manager_id is required. Repeated calls return the same cached address and keep it alive, while new registrations are rate limited per rolling window; unused addresses are dropped after 7 days.

**Authentication:** Public (none required)

#### Request Body

Schema: [`RegisterDepositAddressParams`](#registerdepositaddressparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `manager_id` | `integer` (uint32) \| `null` | No | Manager the deposit routes under. Required (non-zero) when creating a new subaccount (`subaccount_id` omitted or 0); must be 0 or omitted for an existing subaccount — it salts the deposit address, so a nonzero value would mint a distinct escrow for the same destination.<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) | No | _default: `0`_ |
| `wallet` | `string` | Yes | Wallet address to watch for deposits. |

#### Responses

- **`200`** — Success: [`RegisterDepositAddressResult`](#registerdepositaddressresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## System

Rate limits, transaction lookups, and live incidents.

### `POST /public/decode_action`

Runs a hex-encoded Action.data payload through the exchange's own ABI decoder and returns either the decoded fields or the exact reason the bytes were rejected, naming the 32-byte word and the field that broke. Reach for this first when a request fails signature verification (14014): every other route encodes Action.data server-side, so a client whose encoder emits a bad word never sees a decode error - the hashes simply disagree. This is the only route a client's own bytes reach the decoder. Needs no auth and executes nothing.

**Authentication:** Public (none required)

#### Request Body

Schema: [`DecodeActionRequest`](#decodeactionrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_type` | [`DecodableActionType`](#decodableactiontype) | Yes | Which action layout the bytes are meant to be. |
| `encoded_data` | `string` | Yes | ABI-encoded action data (the `Action.data` bytes), 0x-prefixed hex. Same value the `*_debug` routes return as `encoded_data`. |

#### Responses

- **`200`** — Success: [`DecodeActionResponse`](#decodeactionresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/getRateLimits`

Returns the caller's current remaining rate-limit allowances for the active connection, broken out into matching-request, non-matching-request, and per-endpoint buckets. On WebSocket connections it also includes the remaining connection allowance.

**Authentication:** Public (none required)

#### Request Body

Schema: [`EmptyRequest`](#emptyrequest)

#### Responses

- **`200`** — Success: [`RateLimitResult`](#ratelimitresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_live_incidents`

Returns every incident the exchange operators have declared and not yet resolved, each with its label, message, severity (low, medium or high), whether it was raised manually or by an automated monitor, and when it was raised. Takes no parameters. A resolved incident disappears from this list.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetLiveIncidentsParams`](#getliveincidentsparams)

#### Responses

- **`200`** — Success: [`GetLiveIncidentsResponse`](#getliveincidentsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_region_status`

Returns the caller's IP address, its country code and a region status. The status is `geoblocked` if the exchange refuses private write requests from this region, and `ok` if not. A request from a sanctioned region fails with ofac_blocked (16002). Takes no parameters and requires no authentication.

**Authentication:** Public (none required)

#### Request Body

Schema: [`EmptyRequest`](#emptyrequest)

#### Responses

- **`200`** — Success: [`RegionStatusResponse`](#regionstatusresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_time`

Returns the current server time in milliseconds since the UNIX epoch. Takes no parameters and requires no authentication. Use it to align the timestamps and nonces bound into signed actions with the server clock.

**Authentication:** Public (none required)

#### Request Body

Schema: [`EmptyRequest`](#emptyrequest)

#### Responses

- **`200`** — Success: `integer`
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_transaction`

Looks up the settlement lifecycle of a previously submitted operation by its operation UUID (op_uuid). Returns the operation's serialized data along with its batch status, settlement transaction hash, and any error log; the status is null until the operation has been picked up for settlement.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetTransactionParams`](#gettransactionparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`GetTransactionResult`](#gettransactionresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Market Data

Instruments, currencies, tickers, and market-wide feeds.

### `POST /public/get_all_currencies`

Returns detailed metadata for every configured currency, including supported instrument types, risk managers, spot price and 24h-ago price, SRM/portfolio margin collateral discounts, lending borrow/supply APYs, open-interest caps and utilization per manager, and protocol asset addresses. Currencies that exist but have no configured assets are omitted. Public endpoint, no authentication required.

**Authentication:** Public (none required)

#### Request Body

Schema: [`EmptyRequest`](#emptyrequest)

#### Responses

- **`200`** — Success: array<[`Currency`](#currency)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_all_instruments`

Returns a paginated, name-descending list of full instrument definitions filtered by `instrument_type`, optional `currency` and optional `risk_universe_id`, with `page`/`page_size` (max 1000) controls and pagination metadata. For options, `expired` selects the listing: `false` returns live options, `true` returns only expired options. An option enters the expired listing up to a minute before it expires, so it does not drop out of both listings at expiry. Perps and spot ignore `expired`. An empty listing returns `instrument_not_found`; a page past the end returns the last page. An option's `settlement_price` here can lag settlement by a few minutes; `public/get_instrument` returns it at once. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetAllInstrumentsRequest`](#getallinstrumentsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `expired` | `boolean` | Yes |  |
| `instrument_type` | [`AssetType`](#assettype) | Yes |  |
| `page` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `risk_universe_id` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |

#### Responses

- **`200`** — Success: [`GetAllInstrumentsResponse`](#getallinstrumentsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_all_live_instruments`

Returns a sorted list of the names of every currently live instrument (active and within its scheduled activation window). Takes no parameters and returns names only, not full definitions. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`EmptyRequest`](#emptyrequest)

#### Responses

- **`200`** — Success: array<`string`>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_currency`

Returns the full detail record for one currency named by the required `currency` parameter: supported instrument types, risk managers, current and 24h spot price, margin collateral discounts, lending APYs and totals, per-manager open-interest caps and current OI, and protocol asset addresses. Returns a not-found error for unknown currencies. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetCurrencyRequest`](#getcurrencyrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`Currency`](#currency)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_funding_rate_history`

Returns funding-rate OHLC candles for a perpetual instrument (`instrument_name`) over an optional `start_timestamp`/`end_timestamp` window (UTC milliseconds) at a `period` granularity (defaults to 1h; 60s up to 1w supported). Each candle carries open/high/low/close per-hour rates plus a `funding_rate` mirroring the close. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetFundingRateHistoryRequest`](#getfundingratehistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` | Yes |  |
| `period` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`FundingRateHistoryResult`](#fundingratehistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_index_chart_data`

Returns spot index OHLC candles for a `currency` between required `start_timestamp` and `end_timestamp` (UTC seconds) at the given `period` granularity (1m up to 1w). Each candle includes open/high/low/close and a `price` mirroring the close. The requested range is clamped to a maximum number of buckets. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetIndexChartDataRequest`](#getindexchartdatarequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `end_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `period` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: array<[`IndexCandle`](#indexcandle)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_instrument`

Returns the full public definition of one instrument named by `instrument_name`: type, activation window and active status, tick size, min/max/step amounts, maker/taker/base fee rates, pro-rata matching parameters, base/quote currencies, and type-specific details (option, perp, or spot). Expired options remain queryable by `instrument_name`. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetInstrumentRequest`](#getinstrumentrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`Instrument`](#instrument)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_interest_rate_history`

Returns lending borrow/supply APY OHLC candles for a `currency`'s pool over an optional time window (UTC milliseconds) at a `period` of 1h or larger (defaults to 1h; sub-hour periods are rejected). An optional `risk_universe_id` restricts to one pool; otherwise every universe's candles are returned, each tagged and carrying pool total supply/borrow. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetInterestRateHistoryRequest`](#getinterestratehistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `period` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `risk_universe_id` | `integer` (uint32) \| `null` | No | Restrict to one risk universe's pool. Omit to return every universe's candles for the currency (each candle is tagged with its universe).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`InterestRateHistoryResult`](#interestratehistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_latest_signed_feeds`

Returns the most recent oracle-signed feed data — spot, forward, volatility (SVI), rate, perp, and perpetual funding-rate feeds — each with signer addresses and signatures for on-chain submission. Optional `currency` and `expiry` filters narrow the result (use `expiry` 0 for the non-expiry feeds: spot, perp and funding); both default to all. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetLatestSignedFeedsRequest`](#getlatestsignedfeedsrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | Currency filter, (defaults to all currencies) |
| `expiry` | `integer` (uint64) \| `null` | No | Expiry filter for options and forward data (defaults to all expiries). Use `0` to get data only for spot and perpetuals.<br>_min: `0.0`_ |

#### Responses

- **`200`** — Success: [`GetLatestSignedFeedsResponse`](#getlatestsignedfeedsresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_option_settlement_prices`

Returns the settlement price for each settled option expiry of a `currency`, with the expiry date (YYYYMMDD), unix expiry timestamp, and price. Only already-settled expiries are returned. Unknown currencies return a not-found error. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetOptionSettlementPricesRequest`](#getoptionsettlementpricesrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`OptionSettlementPricesResult`](#optionsettlementpricesresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_perp_impact_twap`

Returns TWAPs of the perp mid, ask impact and bid impact prices minus spot for a `currency` between `start_time` and `end_time` (unix seconds).

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetPerpImpactTwapRequest`](#getperpimpacttwaprequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `end_time` | `integer` (int64) | Yes |  |
| `start_time` | `integer` (int64) | Yes |  |

#### Responses

- **`200`** — Success: [`PerpImpactTwapResult`](#perpimpacttwapresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_risk_universes`

Returns every risk universe (the isolated risk-containment boundaries trades never cross), each with its display name and description, its managers — at most one Standard (`SM`) and one Portfolio (`PM2`), each listing the derivative instruments it risk-prices and the collateral assets it accepts with their margin discounts and deposit metadata — and its Security Module. The one call that answers which universe and manager to choose: pick a universe, pick a manager in it, and pass its `manager_id` when depositing to a new subaccount (the accepted collateral entries carry the `asset` address for the deposit). The no-margin fallback universe (id 0) is included; it custodies dead-lettered deposits and lists no tradeable instruments. Public endpoint, no authentication required.

**Authentication:** Public (none required)

#### Request Body

Schema: [`EmptyRequest`](#emptyrequest)

#### Responses

- **`200`** — Success: array<[`RiskUniverse`](#riskuniverse)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_ticker`

Returns the latest ticker snapshot for a single instrument named by `instrument_name`. The payload matches the data of a `ticker_slim.{instrument}.{interval}` subscription update (mark/index prices, best bid/ask, sizes, greeks, and related fields). Returns an error if no ticker is available. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetTickerRequest`](#gettickerrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`TickerSlimSnapshot`](#tickerslimsnapshot)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_tickers`

Returns a map of instrument name to latest ticker snapshot for an `instrument_type`. Options require both `currency` and an 8-digit `expiry_date` (YYYYMMDD); perps and spot accept an optional `currency` (omit to fetch all currencies) and reject `expiry_date`. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetTickersRequest`](#gettickersrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `expiry_date` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_type` | [`AssetType`](#assettype) | Yes |  |

#### Responses

- **`200`** — Success: [`GetTickersResponse`](#gettickersresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_trade_history`

Returns paginated, anonymized trades with optional filters: `trade_id` (a UUID, which overrides all other filters), `instrument_name`, `instrument_type` (erc20/option/perp), `currency`, `subaccount_id`, `batch_status` (a batch-status name; unset returns trades in every batch state), and `from_timestamp`/`to_timestamp`. Without `trade_id`, `subaccount_id` or `instrument_name`, or whenever `batch_status` is set, the window is limited to the 30 days ending at `to_timestamp` (or now). Each trade is enriched with its settlement status and transaction hash. A block trade does not show who traded it: `wallet` is the zero address, and `subaccount_id`, `realized_pnl` and `realized_pnl_excl_fees` are 0. The `subaccount_id` filter does not return block trades. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetPublicTradeHistoryRequest`](#getpublictradehistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No | _default: `null`_ |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `instrument_type` | [`AssetType`](#assettype) \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `trade_id` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`PublicTradesResult`](#publictradesresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_tradingview_chart_data`

Returns traded-price OHLCV candles for an `instrument_name` between required `start_timestamp` and `end_timestamp` (UTC seconds) at the given `period` (1m up to 1w), aggregated from executed trade history. Each candle includes open/high/low/close prices plus USD and contract volume, formatted for charting. Public endpoint.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetTradingviewChartDataRequest`](#gettradingviewchartdatarequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `instrument_name` | `string` | Yes |  |
| `period` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

#### Responses

- **`200`** — Success: array<[`TradingviewCandle`](#tradingviewcandle)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Maker Scoring

Maker programs, score breakdowns, and detailed scoring snapshots.

### `POST /public/get_maker_program_scores`

Returns the wallet-level score breakdown for one maker-program epoch, including square-rooted coverage and quality components, traded-volume multiplier, holder boost, volume, and epoch totals.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetMakerProgramScoresParams`](#getmakerprogramscoresparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `epoch_start_timestamp` | `integer` (int64) | Yes |  |
| `program_name` | `string` | Yes |  |

#### Responses

- **`200`** — Success: [`GetMakerProgramScoresResponse`](#getmakerprogramscoresresponse)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_maker_programs`

Returns every maker-program epoch, including historical epochs, with its asset and currency scope, minimum eligible notional, timestamps, and reward-token amounts. Takes no parameters.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetMakerProgramsParams`](#getmakerprogramsparams)

#### Responses

- **`200`** — Success: array<[`ProgramResponse`](#programresponse)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Referrals

Referral codes and program performance.

### `POST /public/get_all_referral_codes`

Returns every registered referral code along with the owner's wallet address and, when configured, the wallet that receives referral rewards. Takes no parameters.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetAllReferralCodesParams`](#getallreferralcodesparams)

#### Responses

- **`200`** — Success: array<[`Referrer`](#referrer)>
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

### `POST /public/get_referral_performance`

Returns broker-program referral performance for a referral code, identified either by the code itself or by the referrer's wallet, over a requested time window (start_ms to end_ms, capped at 28 days). The response includes total notional volume, referred fees, fee rewards, builder fees collected, the applicable fee-share percentage, and a per-role/currency/instrument-type breakdown, all as decimal strings.

**Authentication:** Public (none required)

#### Request Body

Schema: [`GetReferralPerformanceParams`](#getreferralperformanceparams)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_ms` | `integer` (int64) | Yes | End timestamp in UTC milliseconds. |
| `referral_code` | `string` \| `null` | No | (Optional) referral code.<br>_default: `null`_ |
| `start_ms` | `integer` (int64) | Yes | Start timestamp in UTC milliseconds. |
| `wallet` | `string` \| `null` | No | (Optional) wallet of the referrer.<br>_default: `null`_ |

#### Responses

- **`200`** — Success: [`GetReferralPerformanceResult`](#getreferralperformanceresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Other

Uncategorized.

### `POST /private/get_subaccount_value_history`

**Authentication:** Required (`DeriveSignature`, `DeriveTimestamp`, `DeriveWallet`)

#### Request Body

Schema: [`GetSubaccountValueHistoryRequest`](#getsubaccountvaluehistoryrequest)

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `period` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

#### Responses

- **`200`** — Success: [`SubaccountValueHistoryResult`](#subaccountvaluehistoryresult)
- **`default`** — JSON-RPC error (see Error Codes): { `error`: [`RPCError`](#rpcerror) }

## Schemas

### `AcceptBlockProposalRequest`

The caller's taker side, signed as for `private/execute_block_trade` over the legs of the proposal, in the opposite direction.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `max_fee` | `string` (decimal) | Yes | Highest total fee this side pays, in USD. |
| `nonce` | `string` | Yes |  |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `AccountFeeInfo`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `base_fee_discount` | `string` | Yes |  |
| `option_maker_fee` | `string` \| `null` | No |  |
| `option_taker_fee` | `string` \| `null` | No |  |
| `perp_maker_fee` | `string` \| `null` | No |  |
| `perp_taker_fee` | `string` \| `null` | No |  |
| `rfq_maker_discount` | `string` | Yes |  |
| `rfq_taker_discount` | `string` | Yes |  |
| `spot_maker_fee` | `string` \| `null` | No |  |
| `spot_taker_fee` | `string` \| `null` | No |  |

### `Action`

EIP-712 typed-data Action struct that you sign; its fields are defined below.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | array<`integer` (uint8)> | Yes | ABI-encoded action data (`bytes`). |
| `expiry` | `integer` (uint64) | Yes | Unix timestamp after which the action is invalid (`uint256`).<br>_min: `0.0`_ |
| `module` | [`Address`](#address) | Yes | Module address that will process this action (`address`). |
| `nonce` | `integer` (uint64) | Yes | Replay-protection nonce (`uint256`), interpreted as a UTC-**nanosecond** timestamp: it must fall within the nonce validity window (one day) of the action's timestamp.<br>_min: `0.0`_ |
| `owner` | [`Address`](#address) | Yes | Owner of the subaccount (`address`). |
| `signer` | [`Address`](#address) | Yes | Address that signed this action (`address`). |
| `subaccount_id` | `integer` (uint64) | Yes | Subaccount identifier (`uint256`).<br>_min: `0.0`_ |

### `Address`

20-byte Ethereum address as a 0x-prefixed lowercase hex string.

- **Type:** `string`
- **Constraints:** minLen: `42`, maxLen: `42`, pattern: `^0x[0-9a-fA-F]{40}$`

### `AddressKind`

- **Type:** `string` (enum)
- **Allowed values:** `"evm"`, `"solana"`

### `AggregatedOrdersResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `orders` | array<[`Order`](#order)> | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `AggregatedTriggerOrdersResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `orders` | array<[`Order`](#order)> | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `AlgoType`

- **Type:** `string` (enum)
- **Allowed values:** `"twap"`

### `AssetEntry`

A non-spot asset (option or perp) and its per-universe risk.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `address` | `string` | Yes | EIP-55 checksummed protocol asset address. |
| `name` | `string` | Yes | Registered asset name (e.g. "ETH-OPTION", "ETH-PERP"). |
| `universes` | array<[`AssetUniverse`](#assetuniverse)> | Yes |  |

### `AssetType`

Asset type of the instrument: `"option"`, `"perp"`, or `"erc20"`.

- **Type:** `string` (enum)
- **Allowed values:** `"option"`, `"perp"`, `"erc20"`

### `AssetUniverse`

Per-`(asset, universe)` risk for an option/perp asset: open interest, plus the SRM's perp margin rates on a perp.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `oi` | [`OpenInterestStats`](#openintereststats) | Yes |  |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `risk_universe_name` | `string` \| `null` | No | Display name of the universe (uppercase, e.g. "PRIME"); absent until set by the exchange. |
| `srm_perp_margin_requirements` | [`SrmPerpMarginRequirements`](#srmperpmarginrequirements) \| `null` | No | Absent on an option asset, and where no SRM in this universe prices the currency. |

### `AuctionBidEvent`

One executed bid within an auction. Amounts are decimal strings.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amounts_liquidated` | map<`string`, `string`> | Yes | Change in each of the liquidated account's balances from this bid, keyed by instrument name: a long position taken reads negative, a short one positive. Includes the slice of the account's cash; the bid's own price is `cash_received`, not an entry here. The bidder received the negation. |
| `bidder_id` | `integer` (uint64) | Yes | The subaccount that won this slice.<br>_min: `0.0`_ |
| `cash_received` | `string` | Yes | Cash the liquidated account received for the slice: what the bidder paid in the solvent phase, and negative in the insolvent phase, where the security module pays the bidder instead. |
| `discount_pnl` | `string` | Yes | Always "0" — see the module TODO. |
| `operation_id` | `string` | Yes | Stable uuid of the bid operation: the `op_uuid` `private/liquidate` returned to the bidder. |
| `percent_liquidated` | `string` | Yes | Fraction of the account this bid took; "1" is the whole account. |
| `positions_realized_pnl` | map<`string`, `string`> | Yes | Always empty — see the module TODO. |
| `positions_realized_pnl_excl_fees` | map<`string`, `string`> | Yes | Always empty — see the module TODO. |
| `realized_pnl` | `string` | Yes | Always "0" — see the module TODO. |
| `realized_pnl_excl_fees` | `string` | Yes | Always "0" — see the module TODO. |
| `risk_universe_id` | `integer` (uint32) | Yes | Risk universe of both parties; a bid must come from the liquidatee's.<br>_min: `0.0`_ |
| `timestamp` | `integer` (uint64) | Yes | When the sequencer applied the bid, unix ms.<br>_min: `0.0`_ |
| `tx_hash` | `string` | Yes | Settling L1 transaction; empty until the bid's batch settles. |
| `unit_price` | `string` | Yes | Price the bid filled at for the whole account; `cash_received` is this times `percent_liquidated`. Negative in the insolvent phase. |

### `AuctionHistory`

One auction phase and the bids that filled it.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `auction_id` | `string` | Yes | `{subaccount_id}-{start_time_sec}` — see the module docs. |
| `auction_type` | [`AuctionType`](#auctiontype) | Yes |  |
| `bids` | array<[`AuctionBidEvent`](#auctionbidevent)> | Yes |  |
| `end_timestamp` | `integer` (uint64) \| `null` | No | When the auction ended, unix ms; `null` while still live.<br>_min: `0.0`_ |
| `fee` | `string` | Yes | Liquidation fee charged at auction start; "0" for a phase opened by conversion to insolvent. |
| `risk_universe_id` | `integer` (uint32) | Yes | Risk universe of the liquidated subaccount.<br>_min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) | Yes | Auction/phase clock start, unix ms.<br>_min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | The liquidated (auctioned) subaccount.<br>_min: `0.0`_ |
| `tx_hash` | `string` | Yes | Settling L1 transaction of the op that opened the auction; empty until that batch settles. |

### `AuctionType`

Which phase of the auction this entry describes.

- **Type:** `string` (enum)
- **Allowed values:** `"solvent"`, `"insolvent"`

### `BatchCancelRequest`

An open order of the batch subaccount to cancel.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |

### `BatchCancelResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `error` | [`RPCError`](#rpcerror) \| `null` | No |  |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `status` | [`BatchCancelStatus`](#batchcancelstatus) | Yes |  |

### `BatchCancelStatus`

**oneOf** of:

- `string` enum(`"cancelled"`)
- `string` enum(`"rejected"`) — The order was not cancelled; `error` gives the reason.
- `string` enum(`"pending"`) — The cancel had no result yet when the response was sent.

### `BatchOrderRequest`

`private/batch_order` params.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancels` | array<[`BatchCancelRequest`](#batchcancelrequest)> | No | Open orders to cancel. `orders` and `cancels` hold 1 to 1000 items in total. |
| `orders` | array<[`ReplaceOrderRequest`](#replaceorderrequest)> | No | Post-only limit orders, all with the same signer. An order with `order_id_to_cancel` or `nonce_to_cancel` replaces that order. |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `BatchOrderResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancels` | array<[`BatchCancelResult`](#batchcancelresult)> | Yes |  |
| `orders` | array<[`BatchOrderResult`](#batchorderresult)> | Yes |  |

### `BatchOrderResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_order_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `error` | [`RPCError`](#rpcerror) \| `null` | No |  |
| `limit_price` | `string` (decimal) \| `null` | Yes | Final limit price of the order; a post-only order sent with `reject_post_only: false` can rest at a price other than the signed one. |
| `nonce` | `string` | Yes |  |
| `order_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `status` | [`BatchOrderStatus`](#batchorderstatus) | Yes |  |

### `BatchOrderStatus`

**oneOf** of:

- `string` enum(`"open"`) — The order rests on the book.
- `string` enum(`"rejected"`) — The order was not placed; `error` gives the reason.
- `string` enum(`"pending"`) — The order had no result yet when the response was sent.

### `BatchStatus`

Batch lifecycle status — the single source of lifecycle truth for every operation in the batch (individual ops carry no status of their own). Each stage has a healthy variant and a corresponding `...Error` variant meaning that stage failed. Serialized as the variant name (string) in API responses.

- **Type:** `string` (enum)
- **Allowed values:** `"Batching"`, `"Executing"`, `"Da"`, `"Proving"`, `"Settling"`, `"Settled"`, `"BatchingError"`, `"ExecutingError"`, `"DaError"`, `"ProvingError"`, `"SettlingError"`, `"SettledError"`

### `BlockProposalGetPublicResponse`

Result for `public/get_block_proposals`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `proposals` | array<[`BlockProposalResultPublic`](#blockproposalresultpublic)> | Yes |  |

### `BlockProposalGetResponse`

Result for `private/get_block_proposals`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `proposals` | array<[`BlockProposalPrivateResponse`](#blockproposalprivateresponse)> | Yes |  |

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

### `BlockTradeExecuteResponse`

Result for `private/execute_block_trade`: the trades each side took.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) | Yes | UUID v4 string |
| `maker_trades` | array<[`Trade`](#trade)> | Yes |  |
| `taker_trades` | array<[`Trade`](#trade)> | Yes |  |

### `BlockTradeHistoryResponse`

A block trade as returned by `private/get_block_trades` and `private/get_block_trade`. It holds the caller's side only: the two sides of a block belong to different wallets.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) | Yes | UUID v4 string |
| `liquidity_role` | [`LiquidityRole`](#liquidityrole) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `trades` | array<[`TradeHistoryResponse`](#tradehistoryresponse)> | Yes | One trade per leg. |

### `BlockTradeSideCheckResponse`

Result for `private/simulate_block_trade` and `private/verify_block_trade`: one side's fee and margin if it executed now.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `estimated_fee` | `string` (decimal) | Yes | The side's total fee, `extra_fee` included. |
| `expires_at_sec` | `integer` (int64) \| `null` | No | The last second at which the signed side can execute. Null for an unsigned side. |
| `invalid_reason` | `string` \| `null` | No |  |
| `is_valid` | `boolean` | Yes | False if the side does not have enough margin for its trade and fees, or if the trade takes the subaccount over its maximum asset count. |
| `post_initial_margin` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `pre_initial_margin` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `price_band_max_total_cost` | `string` (decimal) \| `null` | Yes | The highest total cost at which this side is within the RFQ price band, as a decimal string. Null if the currency has no band. |
| `price_band_min_total_cost` | `string` (decimal) \| `null` | Yes | The lowest total cost at which this side is within the RFQ price band, as a decimal string. A negative cost means the side receives. Null if the currency has no band. |
| `within_price_band` | `boolean` \| `null` | No | Whether both sides are within the currency's RFQ price band. Null if it has no band. |

### `BurnSharesRequest`

Fields common to every signed vault action. They appear alongside each endpoint's action-specific parameters in the same request object.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `request_id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |
| `share_price` | `string` (decimal) | Yes | Quoted share price in USD per share, as a decimal string (e.g. `"1"`). |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `withdraw_hash` | `string` | Yes | 0x-prefixed hex of the 32-byte user withdraw-action hash. |

### `CancelAlgoOrderRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelAllAlgoOrdersRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelAllAlgoOrdersResponse`

The literal string `"ok"` returned on success.

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`

### `CancelAllRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancel_algo_orders` | `boolean` \| `null` | No | _default: `null`_ |
| `cancel_trigger_orders` | `boolean` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelAllResponse`

The literal string `"ok"` returned on success.

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`

### `CancelAllTriggerOrdersRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelAllTriggerOrdersResponse`

The literal string `"ok"` returned on success.

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`

### `CancelBatchQuotesRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `nonce` | `string` \| `null` | No | _default: `null`_ |
| `quote_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `rfq_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `CancelBatchResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_ids` | array<`string` (uuid)> | Yes |  |

### `CancelBatchRfqsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `nonce` | `string` \| `null` | No | _default: `null`_ |
| `rfq_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `CancelBatchRfqsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_ids` | array<`string` (uuid)> | Yes |  |

### `CancelBlockProposalRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |
| `wallet` | [`Address`](#address) | Yes | The session's wallet: the maker or the recipient of the proposal. |

### `CancelByInstrumentRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelByInstrumentResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_orders` | `integer` (int64) | Yes |  |

### `CancelByLabelRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `label` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelByLabelResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_orders` | `integer` (int64) | Yes |  |

### `CancelByNonceRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelByNonceResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_orders` | `integer` (int64) | Yes |  |

### `CancelOrderRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelQuoteRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `nonce` | `string` \| `null` | No | _default: `null`_ |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `rfq_id` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `CancelReason`

- **Type:** `string` (enum)
- **Allowed values:** `""`, `"user_request"`, `"mmp_trigger"`, `"insufficient_margin"`, `"signed_max_fee_too_low"`, `"cancel_on_disconnect"`, `"ioc_or_market_partial_fill"`, `"session_key_deregistered"`, `"subaccount_withdrawn"`, `"compliance"`, `"trigger_failed"`, `"validation_failed"`, `"algo_completed"`, `"max_crossed_orders"`

### `CancelRfqRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `CancelRfqResponse`

The literal string `"ok"` returned on success.

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`

### `CancelTriggerOrderRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `CancelVaultRequestRequest`

Fields common to every signed vault action. They appear alongside each endpoint's action-specific parameters in the same request object.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `ChangeSubaccountLabelRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `Collateral`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` | Yes |  |
| `amount_step` | `string` | Yes |  |
| `asset_name` | `string` | Yes |  |
| `asset_type` | `string` | Yes |  |
| `average_price` | `string` | Yes |  |
| `average_price_excl_fees` | `string` | Yes |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `cumulative_interest` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `delta` | `string` | Yes |  |
| `delta_currency` | `string` | Yes |  |
| `initial_margin` | `string` | Yes |  |
| `maintenance_margin` | `string` | Yes |  |
| `mark_price` | `string` | Yes |  |
| `mark_value` | `string` | Yes |  |
| `open_orders_margin` | `string` | Yes |  |
| `pending_interest` | `string` | Yes |  |
| `realized_pnl` | `string` | Yes |  |
| `realized_pnl_excl_fees` | `string` | Yes |  |
| `total_fees` | `string` | Yes |  |
| `unrealized_pnl` | `string` | Yes |  |
| `unrealized_pnl_excl_fees` | `string` | Yes |  |

### `CreateOrderRequest`

`private/order` params.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `algo_duration_sec` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_num_slices` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_type` | [`AlgoType`](#algotype) \| `null` | No | _default: `null`_ |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` \| `null` | No | _default: `null`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes |  |
| `is_atomic_signing` | `boolean` \| `null` | No | _default: `null`_ |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string (e.g. `"3100.5"`) or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` \| `null` | No | Tags the order for market maker protection. Only tagged orders are cancelled by cancel on disconnect.<br>_default: `null`_ |
| `nonce` | `string` | Yes |  |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` \| `null` | No | _default: `null`_ |
| `referral_code` | `string` \| `null` | No | _default: `null`_ |
| `reject_post_only` | `boolean` \| `null` | No | _default: `null`_ |
| `reject_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No | _default: `null`_ |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No | _default: `null`_ |

### `CreateVaultRequest`

Fields common to every signed vault action. They appear alongside each endpoint's action-specific parameters in the same request object.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `benchmark_asset` | [`Address`](#address) \| `null` | No | Spot asset to denominate the high-water mark in. Omit (or null) for the feed-less USD default; set it to charge performance fees only on outperformance measured against that asset.<br>_default: `null`_ |
| `cooldown_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `deposit_spot_asset` | [`Address`](#address) | Yes |  |
| `initial_deposit` | `string` (decimal) | Yes | Initial deposit in the vault's deposit asset, as a USD decimal string (e.g. `"15000"`). |
| `initial_share_price_usd` | `string` (decimal) | Yes | Initial share price the vault is seeded at, in USD, as a decimal string (e.g. `"1"` or `"100"`). Must lie within the protocol's permitted range. |
| `management_fee_bps` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `manager_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`). |
| `max_slippage_bps` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `performance_fee_bps` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |

### `Currency`

A currency's spot price and its assets grouped by type. Managers risking the currency are listed per universe under `managers`; asset-level risk — OI, lending, and discounts — lives under each asset's `universes`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `managers` | array<[`UniverseManagers`](#universemanagers)> | Yes | Managers risk-pricing this currency, one entry per universe where at least one manager covers it. |
| `market_type` | [`MarketType`](#markettype) | Yes | Which instrument/collateral classes the currency is enabled for. |
| `option` | [`AssetEntry`](#assetentry) \| `null` | No | The option asset for this currency, if one is registered. |
| `perp` | [`AssetEntry`](#assetentry) \| `null` | No | The perp asset for this currency, if one is registered. |
| `spot` | array<[`SpotAssetEntry`](#spotassetentry)> | Yes | Every spot asset registered to this currency (e.g. lending "USDC" and non-lending "USDC-NL"). |
| `spot_price` | `string` | Yes |  |
| `spot_price_24h` | `string` \| `null` | No |  |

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

### `DecodableActionType`

Which action codec to run the bytes through. A module address is not enough on its own: the RFQ module signs two different layouts, and the vault module signs seven.

- **Type:** `string` (enum)
- **Allowed values:** `"order"`, `"rfq_maker"`, `"rfq_taker"`, `"transfer"`, `"external_transfer"`, `"withdrawal"`, `"liquidation"`, `"set_session_key"`, `"update_whitelisted_recipients"`, `"delete_subaccount"`, `"vault_deposit"`, `"vault_withdraw"`, `"vault_cancel"`, `"vault_create"`, `"vault_mint_shares"`, `"vault_burn_shares"`, `"vault_force_burn"`

### `DecodeActionRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_type` | [`DecodableActionType`](#decodableactiontype) | Yes | Which action layout the bytes are meant to be. |
| `encoded_data` | `string` | Yes | ABI-encoded action data (the `Action.data` bytes), 0x-prefixed hex. Same value the `*_debug` routes return as `encoded_data`. |

### `DecodeActionResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_type` | [`DecodableActionType`](#decodableactiontype) | Yes | Echoed back so a batch of probes stays attributable. |
| `decoded` | `any` | Yes | The decoded fields. Decimal values are at the protocol's 1e12 scale — the wire carries 1e18, and the codec rejects anything that does not convert exactly. |

### `DeleteSubaccountRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `DeleteSubaccountResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `DepositBridgeOrigin`

Where a credited deposit came from. Named apart from `PendingDepositBridgeOrigin` because schemars shares one namespace and would emit an order-dependent name.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `rail` | `string` | Yes | Bridge protocol: `lifi`, `layerzero` or `ccip`. |
| `source_address` | `string` \| `null` | No | Their wallet on that chain, lower-cased; absent when the rail gave none. |
| `source_chain_id` | `integer` (uint64) | Yes | Chain the user sent from.<br>_min: `0.0`_ |
| `source_tx_hash` | `string` | Yes | Their transaction on that chain. |

### `DepositEntry`

`amount` and `fee` are decimal strings (e.g. `"1.1"`); the net credited amount is `amount - fee`. `operation_id`/`batch_uuid` are stable uuids.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_id` | `integer` (uint64) \| `null` | No | _min: `0.0`_ |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `asset` | `string` | Yes |  |
| `batch_status` | [`BatchStatus`](#batchstatus) | Yes |  |
| `batch_uuid` | `string` | Yes |  |
| `bridge_origin` | [`DepositBridgeOrigin`](#depositbridgeorigin) \| `null` | No | Absent for a plain L1 deposit, a bridge sent outside Derive's own quotes, or a sweep that credited several bridges at once. |
| `fallback_error_code` | `integer` (int64) \| `null` | No | Error code for the deposit's failure to reach its target subaccount. |
| `fallback_error_data` | `string` \| `null` | No | Null for an internal error, whose text stays internal. |
| `fallback_error_message` | `string` \| `null` | No | Null for an internal error, whose text stays internal. |
| `fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `is_fallback` | `boolean` | Yes | The deposit could not reach its target, so it was credited to the wallet's fallback subaccount instead. |
| `l1_sender` | `string` \| `null` | No | Who sent those funds on L1: the depositor's wallet, an exchange, or a bridge's relayer. Absent exactly when `l1_tx_hash` is. |
| `l1_tx_hash` | `string` \| `null` | No | The L1 transaction that moved the funds into the escrow. Absent when no tracked L1 row backs the deposit, or when one action credited several transfers at once. |
| `new_subaccount` | `boolean` | Yes |  |
| `operation_id` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (uint64) | Yes | Unix milliseconds.<br>_min: `0.0`_ |
| `tx_hash` | `string` \| `null` | No | The settlement batch's commit, `null` until the batch settles. Not the deposit's own L1 transaction: that is `l1_tx_hash`. |
| `wallet` | `string` | Yes |  |

### `DepositHistoryResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `deposits` | array<[`DepositEntry`](#depositentry)> | Yes |  |

### `Direction`

- **Type:** `string` (enum)
- **Allowed values:** `"buy"`, `"sell"`

### `EditSessionKeyRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `ip_whitelist` | array<`string`> \| `null` | No | _default: `null`_ |
| `label` | `string` \| `null` | No | Send `null` to clear the label; omit the field to leave it unchanged.<br>_default: `null`_ |
| `offchain_scopes` | array<`string`> \| `null` | No | _default: `null`_ |
| `public_session_key` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

### `EmptyRequest`

This method takes no parameters; send an empty object `{}`.

Braced rather than a unit struct so schemars emits `{"type": "object"}`: a unit struct emits `null`, which contradicts the line above and forced every generated client to cast around the params type.

- **Type:** `object`

### `Erc20Details`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `decimals` | `integer` (uint8) | Yes | _min: `0.0`_ |
| `underlying_erc20` | `string` \| `null` | No | On-chain ERC20 token deposited into the spot asset (informational). |

### `ExecuteBlockTradeRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `maker_params` | [`SignedBlockTradeSideRequest`](#signedblocktradesiderequest) | Yes |  |
| `taker_params` | [`SignedBlockTradeSideRequest`](#signedblocktradesiderequest) | Yes |  |

### `ExecuteQuoteRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `enable_taker_protection` | `boolean` | No | If true, reject the execution with `QuoteTakerCostTooHigh` when the orderbook fills the same legs at a lower total cost. The check is skipped when the orderbook cannot fill every leg in full. The RFQ's `max_total_cost` and `min_total_cost` are not checked here.<br>_default: `false`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nonce` | `string` | Yes |  |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `referral_code` | `string` | No | _default: `""`_ |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `ExpirySettlementPrice`

One settled expiry and its settlement price.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry_date` | `string` | Yes | Expiry date in `YYYYMMDD` format. |
| `price` | `string` \| `null` | No | Settlement price. Only settled expiries are returned, so never null. |
| `utc_expiry_sec` | `integer` (uint64) | Yes | UTC timestamp of expiry, unix seconds.<br>_min: `0.0`_ |

### `ExternalTransferActionDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `asset` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `new_subaccount_manager` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `recipient_address` | `string` | Yes |  |
| `sub_id` | `string` | Yes |  |
| `to_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `ForceBurnRequest`

Fields common to every signed vault action. They appear alongside each endpoint's action-specific parameters in the same request object.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `holder` | [`Address`](#address) | Yes | The shareholder being exited. |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |

### `ForwardFeedDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `confidence` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `deadline` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `fwd_diff` | `string` | Yes |  |
| `signatures` | [`OracleSignatureDataResponse`](#oraclesignaturedataresponse) | Yes |  |
| `spot_aggregate_latest` | `string` | Yes |  |
| `spot_aggregate_start` | `string` | Yes |  |
| `timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `ForwardedToken`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `bridge_type` | `string` | Yes | `native-oft`, `oft` or `ccip`. |
| `symbol` | `string` | Yes |  |
| `token` | `string` | Yes | Ethereum token to withdraw. |

### `FundingFeedDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `confidence` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `deadline` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `funding_rate` | `string` | Yes | Per-hour funding rate as a decimal string. |
| `signatures` | [`OracleSignatureDataResponse`](#oraclesignaturedataresponse) | Yes |  |
| `timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `FundingRateCandle`

Single funding-rate OHLC candle. `funding_rate` mirrors `close` for backward compatibility with the pre-OHLC response shape; `timestamp` is the bucket start in UTC milliseconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `close` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `funding_rate` | `string` | Yes |  |
| `high` | `string` | Yes |  |
| `low` | `string` | Yes |  |
| `open` | `string` | Yes |  |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (int64) | Yes |  |

### `FundingRateHistoryResult`

Response shape for `public/get_funding_rate_history`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `funding_rate_history` | array<[`FundingRateCandle`](#fundingratecandle)> | Yes |  |

### `GetAccountRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

### `GetAlgoOrdersRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `GetAllInstrumentsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `expired` | `boolean` | Yes |  |
| `instrument_type` | [`AssetType`](#assettype) | Yes |  |
| `page` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `risk_universe_id` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |

### `GetAllInstrumentsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instruments` | array<[`Instrument`](#instrument)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |

### `GetAllPortfoliosRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

### `GetAllReferralCodesParams`

- **Type:** `object`

### `GetBlockProposalsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes | The session's wallet. |

### `GetBlockTradeRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trade_id` | `string` (uuid) | Yes | The `block_trade_id` of the block's trades. |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetBlockTradesRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) \| `null` | No | Returns the blocks in which any of the caller's trades has this direction.<br>_default: `null`_ |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | Returns the blocks with a trade in this instrument.<br>_default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetCollateralsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetCuratedVaultsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The curator wallet (0x hex). |

### `GetCurrencyRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |

### `GetDepositHistoryRequest`

Parameters for `private/get_deposit_history`. Takes `subaccount_id` plus an optional `[start_timestamp, end_timestamp]` window in unix milliseconds. `wallet`, when set, takes precedence over `subaccount_id` and returns the whole wallet's deposits. Results are capped at 1000 rows.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded / now).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetErc20TransferHistoryRequest`

Parameters for `private/get_erc20_transfer_history`. Matches `get_withdrawal_history`: `subaccount_id` plus an optional `[start_timestamp, end_timestamp]` window in unix milliseconds. `wallet`, when set, takes precedence over `subaccount_id` and returns the whole wallet's transfers. Results are capped at 1000 rows.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded / now).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetFundingHistoryRequest`

Parameters for `private/get_funding_history`.

`subaccount_id`, `start_timestamp`, and `end_timestamp` accept either a JSON number or a string-encoded integer. Pagination is `page` >= 1, `page_size` in 1..=1000.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetFundingRateHistoryRequest`

Parameters for `public/get_funding_rate_history`. Timestamp fields accept either a JSON number or a string-encoded integer, and are UTC milliseconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` | Yes |  |
| `period` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |

### `GetIndexChartDataRequest`

Parameters for `public/get_index_chart_data`. Numeric fields accept either a JSON number or a string-encoded integer. Timestamps are UTC seconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `end_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `period` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetInstrumentRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |

### `GetInterestHistoryRequest`

Parameters for `private/get_interest_history`. `wallet`, when set, takes precedence over `subaccount_id` and returns the whole wallet's settlements. `[start_timestamp, end_timestamp]` is a unix-millisecond window. Results are capped at 1000 rows, newest first.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: now / unbounded).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetInterestRateHistoryRequest`

Parameters for `public/get_interest_rate_history`. Timestamp fields accept either a JSON number or a string-encoded integer, and are UTC milliseconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `period` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `risk_universe_id` | `integer` (uint32) \| `null` | No | Restrict to one risk universe's pool. Omit to return every universe's candles for the currency (each candle is tagged with its universe).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |

### `GetLatestSignedFeedsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | Currency filter, (defaults to all currencies) |
| `expiry` | `integer` (uint64) \| `null` | No | Expiry filter for options and forward data (defaults to all expiries). Use `0` to get data only for spot and perpetuals.<br>_min: `0.0`_ |

### `GetLatestSignedFeedsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `funding_data` | map<`string`, [`FundingFeedDataResponse`](#fundingfeeddataresponse)> | Yes | currency -> latest funding-rate feed data |
| `fwd_data` | map<`string`, map<`string`, [`ForwardFeedDataResponse`](#forwardfeeddataresponse)>> | Yes | currency -> expiry -> latest forward feed data |
| `perp_data` | map<`string`, map<`string`, [`PerpFeedDataResponse`](#perpfeeddataresponse)>> | Yes | currency -> feed type -> latest perp feed data |
| `rate_data` | map<`string`, map<`string`, [`RateFeedDataResponse`](#ratefeeddataresponse)>> | Yes | currency -> expiry -> latest rate feed data |
| `spot_data` | map<`string`, [`SpotFeedDataResponse`](#spotfeeddataresponse)> | Yes | currency -> latest spot feed data |
| `vol_data` | map<`string`, map<`string`, [`VolFeedDataResponse`](#volfeeddataresponse)>> | Yes | currency -> expiry -> latest vol feed data |

### `GetLiquidationHistoryRequest`

Parameters for `public/get_liquidation_history`. Omit `subaccount_id` to span every account. `[start_timestamp, end_timestamp]` is a unix-millisecond window over the auction *start*.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded).<br>_default: `null`, min: `0.0`_ |
| `page` | `integer` (uint32) \| `null` | No | Page number, 1-based (default 1).<br>_default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | Results per page (default 100, max 1000).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |

### `GetLiveBurnRequestsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `limit` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetLiveIncidentsParams`

- **Type:** `object`

### `GetLiveIncidentsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `incidents` | array<[`IncidentResponse`](#incidentresponse)> | Yes | List of ongoing incidents |

### `GetLiveMintRequestsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `limit` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetLiveVaultRequestsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

### `GetMakerProgramScoresParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `epoch_start_timestamp` | `integer` (int64) | Yes |  |
| `program_name` | `string` | Yes |  |

### `GetMakerProgramScoresResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `program` | [`ProgramResponse`](#programresponse) | Yes |  |
| `scores` | array<[`ScoreBreakdown`](#scorebreakdown)> | Yes |  |
| `total_score` | `string` | Yes |  |
| `total_volume` | `string` | Yes |  |

### `GetMakerProgramsParams`

- **Type:** `object`

### `GetMakerRfqHistoryRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) \| `null` | No | Start of the RFQ creation-time window, in ms. Defaults to 30 days before the earlier of `to_timestamp` and now.<br>_default: `null`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_subaccount_id` | `integer` (int64) \| `null` | No | Only RFQs sent from this taker subaccount.<br>_default: `null`_ |
| `status` | [`RFQStatus`](#rfqstatus) \| `null` | No | `filled`, `cancelled` or `expired`. Omit for all three.<br>_default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | End of the RFQ creation-time window, in ms.<br>_default: `9223372036854775807`_ |

### `GetMarginResponse`

Result of `public/get_margin` / `private/get_margin`: net margin (MtM minus requirement; positive = healthy) before and after the simulated changes, as USD decimal strings.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `is_valid_trade` | `boolean` | Yes | `true` when post-change initial margin passes, or the change is risk-reducing while maintenance margin stays healthy. |
| `post_initial_margin` | `string` | Yes |  |
| `post_maintenance_margin` | `string` | Yes |  |
| `pre_initial_margin` | `string` | Yes |  |
| `pre_maintenance_margin` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | `0` for the public simulated-portfolio variant.<br>_min: `0.0`_ |

### `GetOnchainActionHistoryParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_type` | `integer` (uint64) \| `null` | No | On-chain `actionType` id.<br>_default: `null`, min: `0.0`_ |
| `end_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | L1 sender of the action (any hex casing).<br>_default: `null`_ |

### `GetOnchainActionHistoryResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `actions` | array<[`OnchainActionHistoryEntry`](#onchainactionhistoryentry)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |

### `GetOpenOrdersRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `GetOptionSettlementHistoryParams`

Parameters for `private/get_option_settlement_history`. One of `wallet` or `subaccount_id` must be provided; `wallet` returns every subaccount's settlements.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetOptionSettlementPricesRequest`

Parameters for `public/get_option_settlement_prices`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |

### `GetOrderHistoryRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetOrderRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `order_id` | `string` (uuid) | Yes | UUID v4 string |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `GetPendingDepositsParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | Wallet the pending deposits credit. |

### `GetPendingDepositsResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pending_deposits` | array<[`PendingDepositEntry`](#pendingdepositentry)> | Yes | L1 deposits, plus every bridge in flight or settled inside [`BRIDGE_HISTORY_WINDOW_MS`], each exactly once. |
| `wallet` | `string` | Yes |  |

### `GetPerpImpactTwapRequest`

Parameters for `public/get_perp_impact_twap`. Timestamps are unix seconds, as either a JSON number or a string-encoded integer.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `end_time` | `integer` (int64) | Yes |  |
| `start_time` | `integer` (int64) | Yes |  |

### `GetPositionsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetPublicTradeHistoryRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No | _default: `null`_ |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `instrument_type` | [`AssetType`](#assettype) \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `trade_id` | `string` \| `null` | No | _default: `null`_ |

### `GetQuotesRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `quote_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

### `GetReferralPerformanceParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_ms` | `integer` (int64) | Yes | End timestamp in UTC milliseconds. |
| `referral_code` | `string` \| `null` | No | (Optional) referral code.<br>_default: `null`_ |
| `start_ms` | `integer` (int64) | Yes | Start timestamp in UTC milliseconds. |
| `wallet` | `string` \| `null` | No | (Optional) wallet of the referrer.<br>_default: `null`_ |

### `GetReferralPerformanceResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `fee_share_percentage` | `string` | Yes |  |
| `referral_code` | `string` | Yes |  |
| `rewards` | map<`string`, map<`string`, map<`string`, [`ReferralPerformanceByInstrumentType`](#referralperformancebyinstrumenttype)>>> | Yes | Performance by liquidity role / currency / instrument type. |
| `stdrv_balance` | `string` | Yes |  |
| `total_builder_fee_collected` | `string` | Yes |  |
| `total_fee_rewards` | `string` | Yes |  |
| `total_notional_volume` | `string` | Yes |  |
| `total_referred_fees` | `string` | Yes |  |

### `GetRfqsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

### `GetShareholderVaultsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

### `GetSubaccountRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetSubaccountValueHistoryRequest`

`wallet`, when set, takes precedence over `subaccount_id`. The window is unix milliseconds; `period` is seconds and must be one the sampler's tables cover.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `period` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetSubaccountsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

### `GetTickerRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `instrument_name` | `string` | Yes |  |

### `GetTickersRequest`

Parameters for `public/get_tickers`. `expiry_date` accepts either a JSON number or a string-encoded 8-digit date (e.g. `20260511`).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `expiry_date` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_type` | [`AssetType`](#assettype) | Yes |  |

### `GetTickersResponse`

A map of instrument name to ticker: `{"tickers": {<instrument_name>: <ticker_data>}}`. Each ticker value matches the payload of a `ticker_slim.{instrument_name}.{interval}` subscription update.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `tickers` | map<`string`, [`TickerSlimSnapshot`](#tickerslimsnapshot)> | Yes |  |

### `GetTradeHistoryRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `instrument_name` | `string` \| `null` | No | _default: `null`_ |
| `order_id` | `string` \| `null` | No | _default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `quote_id` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `to_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `GetTradingviewChartDataRequest`

Parameters for `public/get_tradingview_chart_data`. Numeric fields accept either a JSON number or a string-encoded integer. Timestamps are UTC seconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `instrument_name` | `string` | Yes |  |
| `period` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetTransactionParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |

### `GetTransactionResult`

`status` is the operation's batch status; `null` until the operation has been picked up for settlement.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | `string` | Yes |  |
| `error_log` | `string` \| `null` | No |  |
| `status` | [`BatchStatus`](#batchstatus) \| `null` | No |  |
| `transaction_hash` | `string` \| `null` | No |  |

### `GetTriggerOrdersRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `GetVaultActionHistoryRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `event_type` | `string` \| `null` | No | Optional: "vault_deposit" \| "vault_withdraw" \| "vault_fee_accrual".<br>_default: `null`_ |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetVaultPerformanceHistoryRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from` | `integer` (int64) \| `null` | No | Optional inclusive lower bound (unix seconds).<br>_default: `null`_ |
| `limit` | `integer` (uint64) \| `null` | No | Max points to return, newest first (default 1000, capped at 10000).<br>_default: `null`, min: `0.0`_ |
| `resolution` | [`PerformanceResolution`](#performanceresolution) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to` | `integer` (int64) \| `null` | No | Optional exclusive upper bound (unix seconds).<br>_default: `null`_ |

### `GetVaultRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `GetVaultRequestHistoryRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `page` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `page_size` | `integer` (uint32) \| `null` | No | _default: `null`, min: `0.0`_ |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

### `GetVaultSharesRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes | The shareholder wallet (0x hex). |

### `GetVaultsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `page` | `integer` (uint) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint) | No | _default: `100`, min: `0.0`_ |

### `GetWalletsFromSessionKeyRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `public_session_key` | `string` | Yes |  |
| `scope` | [`OffchainKeyScope`](#offchainkeyscope) \| `null` | No | _default: `null`_ |

### `GetWithdrawAddressesParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

### `GetWithdrawAddressesResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `withdraw_addresses` | array<[`WithdrawAddressEntry`](#withdrawaddressentry)> | Yes | The account's EVM withdraw addresses (their recipient is the wallet) and every withdraw address on its `whitelisted_recipients`, oldest first. |

### `GetWithdrawalHistoryRequest`

Parameters for `private/get_withdrawal_history`. Matches `get_deposit_history`: `subaccount_id` plus an optional `[start_timestamp, end_timestamp]` window in unix milliseconds. `wallet`, when set, takes precedence over `subaccount_id` and returns the whole wallet's withdrawals. Results are capped at 1000 rows.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `end_timestamp` | `integer` (uint64) \| `null` | No | End of the window, unix milliseconds (default: unbounded / now).<br>_default: `null`, min: `0.0`_ |
| `start_timestamp` | `integer` (uint64) \| `null` | No | Start of the window, unix milliseconds (default 0).<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `wallet` | `string` \| `null` | No | _default: `null`_ |

### `IncidentResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `creation_timestamp_sec` | `integer` (int64) | Yes | Timestamp of incident in UTC sec |
| `label` | `string` | Yes | Incident label |
| `message` | `string` | Yes | Incident message |
| `monitor_type` | [`MonitorType`](#monitortype) | Yes | Incident trigger type |
| `severity` | [`Severity`](#severity) | Yes | Incident severity |

### `IndexCandle`

Single spot OHLC candle in `public/get_index_chart_data`. `price` mirrors the close; `timestamp` and `timestamp_bucket` are the bucket start in UTC seconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `close_price` | `string` | Yes |  |
| `high_price` | `string` | Yes |  |
| `low_price` | `string` | Yes |  |
| `open_price` | `string` | Yes |  |
| `price` | `string` | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `timestamp_bucket` | `integer` (int64) | Yes |  |

### `Instrument`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount_step` | `string` | Yes |  |
| `base_asset_address` | `string` | Yes | The traded asset's contract address — word 0 (`asset`) of the order action `data`. Use this (not `erc20_details`) when signing an order. |
| `base_asset_sub_id` | `string` | Yes | The traded asset's sub-id — word 1 (`subId`) of the order action `data`. Decimal string; `"0"` for perps and spot. |
| `base_currency` | `string` | Yes |  |
| `base_fee` | `string` | Yes |  |
| `erc20_details` | [`SpotPublicDetails`](#spotpublicdetails) \| `null` | No |  |
| `fifo_min_allocation` | `string` | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `instrument_type` | [`AssetType`](#assettype) | Yes |  |
| `is_active` | `boolean` | Yes |  |
| `maker_fee_rate` | `string` | Yes |  |
| `mark_price_fee_rate_cap` | `string` \| `null` | No |  |
| `maximum_amount` | `string` | Yes |  |
| `minimum_amount` | `string` | Yes |  |
| `option_details` | [`OptionDetails`](#optiondetails) \| `null` | No |  |
| `perp_details` | [`PerpDetails`](#perpdetails) \| `null` | No |  |
| `pro_rata_amount_step` | `string` | Yes |  |
| `pro_rata_fraction` | `string` | Yes |  |
| `quote_currency` | `string` | Yes |  |
| `risk_universe_id` | `integer` (uint32) | Yes | Only subaccounts in this risk universe can trade the instrument.<br>_min: `0.0`_ |
| `scheduled_activation` | `integer` (int64) | Yes |  |
| `scheduled_deactivation` | `integer` (int64) | Yes |  |
| `taker_fee_rate` | `string` | Yes |  |
| `tick_size` | `string` | Yes |  |

### `InterestHistoryResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `events` | array<[`InterestPayment`](#interestpayment)> | Yes |  |

### `InterestPayment`

One realized interest settlement. `interest` is a decimal string; negative = paid, positive = received. `timestamp` is unix ms.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `asset` | `string` \| `null` | No | Name of the asset the interest settled on (e.g. `"USDC"`); null if the asset is not in the asset config table. |
| `interest` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (int64) | Yes |  |

### `InterestRateCandle`

One interest-rate candle: OHLC of the annualized borrow and supply APY plus the pool totals at the bucket close. `timestamp` is the bucket start in UTC milliseconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `borrow_apy` | [`Ohlc`](#ohlc) | Yes |  |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `supply_apy` | [`Ohlc`](#ohlc) | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `total_borrow` | `string` | Yes |  |
| `total_supply` | `string` | Yes |  |

### `InterestRateHistoryResult`

Response shape for `public/get_interest_rate_history`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `interest_rate_history` | array<[`InterestRateCandle`](#interestratecandle)> | Yes |  |

### `InvalidateBlockTradeSignatureRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes | The `nonce` of the signed side. |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount of the signed side.<br>_min: `0.0`_ |

### `InvalidateBlockTradeSignatureResponse`

The literal string `"ok"` returned on success.

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`

### `LegUnpricedParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `direction` | [`Direction`](#direction) | Yes |  |
| `instrument_name` | `string` | Yes |  |

### `LendingDetails`

Lending pool stats for a `(spot_asset, universe)` pair. The pool's total supply is reported in the `current_open_interest` field.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `borrow_apy` | `string` | Yes |  |
| `supply_apy` | `string` | Yes |  |
| `total_borrow` | `string` | Yes |  |
| `total_borrow_cap` | `string` | Yes | Borrow ceiling for this lending asset in this universe. |

### `LiquidationHistoryResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `auctions` | array<[`AuctionHistory`](#auctionhistory)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |

### `LiquidityRole`

- **Type:** `string` (enum)
- **Allowed values:** `"maker"`, `"taker"`

### `LiveAuction`

One ongoing auction, priced for a maximal bid at `timestamp`. The price decays with wall-clock and moves with the account's mark-to-market, so a quote is only good for the instant it was taken.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | Only set when the auctioned account is not on standard margin. |
| `estimated_bid_price` | `string` | Yes | Discounted mark value of the whole account, not scaled by the bid percent. Negative for an insolvent auction, where the bidder is paid. |
| `estimated_discount_pnl` | `string` | Yes | Profit relative to `estimated_mtm` if the bid fills at `estimated_percent_bid` and `estimated_bid_price`. |
| `estimated_mtm` | `string` | Yes | Undiscounted mark value of the whole account, net of cash already paid in by earlier bidders. |
| `estimated_percent_bid` | `string` | Yes | The largest fraction of the account a bid can take right now. |
| `margin_type` | `string` | Yes | Bid from an account on the same margin type to avoid unsupported-currency and max-account-size errors. |
| `min_price_limit` | `string` | Yes | Cash required to buy `estimated_percent_bid` of the account — the `price_limit` to pass to `private/liquidate`. Scale it down in proportion if bidding less. |
| `risk_universe_id` | `integer` (uint32) | Yes | Risk universe of the auctioned account. A bid from a subaccount in any other universe is rejected.<br>_min: `0.0`_ |
| `subaccount_balances` | map<`string`, `string`> | Yes | Balance per asset name. A bid acquires `estimated_percent_bid` of each. |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (int64) | Yes | Milliseconds since epoch at which this quote was priced. |

### `ManagerCollateral`

A spot asset the manager accepts as collateral, with deposit metadata and the manager's margin discounts for it ("1" = full credit, cash).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `address` | `string` | Yes | EIP-55 checksummed protocol asset address — the `asset` argument when depositing. |
| `erc20` | [`Erc20Details`](#erc20details) | Yes |  |
| `im_discount` | `string` | Yes | Initial-margin credit for the asset under this manager. |
| `min_deposit_usd` | `string` | Yes |  |
| `mm_discount` | `string` | Yes | Maintenance-margin credit for the asset under this manager. |
| `name` | `string` | Yes | Registered asset name (e.g. "USDC"). |

### `MarginType`

Margin model applied by a manager: `SM` (standard, cross-collateral) or `PM2` (portfolio, scenario-based netting).

- **Type:** `string` (enum)
- **Allowed values:** `"SM"`, `"PM2"`

### `MarginWatchRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `is_delayed_liquidation` | `boolean` | No | `true` returns margins under the subaccount's delayed-liquidation override. Rejected for a subaccount without one.<br>_default: `false`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `MarketType`

- **Type:** `string` (enum)
- **Allowed values:** `"ALL"`, `"SRM_BASE_ONLY"`, `"SRM_OPTION_ONLY"`, `"SRM_PERP_ONLY"`, `"CASH"`

### `MintSharesRequest`

Fields common to every signed vault action. They appear alongside each endpoint's action-specific parameters in the same request object.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `deposit_hash` | `string` | Yes | 0x-prefixed hex of the 32-byte user deposit-action hash. |
| `nonce` | `string` | Yes |  |
| `request_id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |
| `share_price` | `string` (decimal) | Yes | Quoted share price in USD per share, as a decimal string (e.g. `"1.02"`). |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |

### `MmpConfigResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `is_frozen` | `boolean` | Yes |  |
| `mmp_amount_limit` | `string` | Yes |  |
| `mmp_delta_limit` | `string` | Yes |  |
| `mmp_frozen_time` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `mmp_interval` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `mmp_unfreeze_time` | `integer` (int64) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `MmpScopeRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `MonitorType`

- **Type:** `string` (enum)
- **Allowed values:** `"manual"`, `"auto"`

### `MultipleVaultRequestsResponse`

Returned by `get_live_mint_requests` / `get_live_burn_requests`: a FIFO page plus the queue's total live length (so the caller can paginate).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `requests` | array<[`VaultRequestResponse`](#vaultrequestresponse)> | Yes |  |
| `total` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `OffchainAckResponse`

A generic `{ "status": "ok" }` acknowledgement returned by fire-and-forget operations that have no data to return (e.g. updating account settings, MMP config, or the active currency).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `status` | `string` | Yes |  |

### `OffchainKeyScope`

Additional permission scopes enforced off-chain (not part of the on-chain session-key scopes).

**oneOf** of:

- `string` enum(`"account_info"`)
- `string` enum(`"block_trade"`) — Sign, submit, check or invalidate block trades. RFQ scopes do not cover them.

### `Ohlc`

Open, high, low, and close for one series, each a decimal string.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `close` | `string` | Yes |  |
| `high` | `string` | Yes |  |
| `low` | `string` | Yes |  |
| `open` | `string` | Yes |  |

### `OnchainActionHistoryEntry`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `acc` | `string` | Yes | Rolling accumulator from the ActionQueued event, 0x-hex. |
| `action_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `action_type` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `action_type_label` | `string` | Yes |  |
| `block_number` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `data` | `string` | Yes | Raw action calldata, 0x-hex. |
| `error_code` | `integer` (int64) \| `null` | No | Most recent submit rejection; null if the action never failed. Kept on applied/fallback rows as the reason the action struggled. |
| `error_data` | `string` \| `null` | No | The rejection's specifics, e.g. the wallet and cap it hit. Null for an internal error, whose text stays internal as on every other endpoint. |
| `error_message` | `string` \| `null` | No |  |
| `fallback_at` | `integer` (int64) \| `null` | No | Unix ms the action was escalated with `fallback=true`; null if never escalated. |
| `first_failed_at` | `integer` (int64) \| `null` | No | Unix ms of the first failed submit; null if the action never failed. |
| `l1_sender` | `string` | Yes |  |
| `last_failed_at` | `integer` (int64) \| `null` | No | Unix ms of the most recent failed submit; null if never failed. |
| `op_uuid` | `string` \| `null` | No | Operation uuid assigned by the sequencer; null until applied. |
| `queue` | `string` | Yes | Onchain queue: 'public' or 'admin'. |
| `skip_reason` | `string` \| `null` | No | The rendered rejection behind `skip_reason_code`, e.g. the risk-gate error or the owning wallet on 'sender_not_owner'. |
| `skip_reason_code` | `string` \| `null` | No | Why the protocol consumed an L1 escape-hatch withdrawal without moving funds: 'undecodable_payload' \| 'unknown_subaccount' \| 'sender_not_owner' \| 'rejected'. Null for every other action, and for a withdrawal that paid out.<br>Distinct from `error_code`/`error_message`, which are the listener's *submit* rejections. A skip is a successful submit — `status` stays 'applied' — that the protocol then declined to execute; the action is spent and is never retried. |
| `status` | `string` | Yes | Sequencer applied states: 'applied' \| 'applied_with_fallback' Failed States: 'instant_fallback' \| 'retry_then_fallback' \| 'never_escalate' |
| `tx_hash` | `string` \| `null` | No |  |
| `updated_at` | `integer` (int64) | Yes | Unix ms of the latest state change. |

### `OpenInterestStats`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `current_open_interest` | `string` | Yes |  |
| `interest_cap` | `string` | Yes |  |

### `OptionDetails`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `index` | `string` | Yes |  |
| `option_type` | `string` | Yes |  |
| `settlement_price` | `string` \| `null` | No |  |
| `strike` | `string` | Yes |  |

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

### `OptionSettlementHistoryResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `settlements` | array<[`OptionSettlementResponse`](#optionsettlementresponse)> | Yes |  |

### `OptionSettlementPricesResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiries` | array<[`ExpirySettlementPrice`](#expirysettlementprice)> | Yes |  |

### `OptionSettlementResponse`

One settled option position.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Settled balance (negative = short, positive = long). |
| `expiry` | `integer` (uint64) | Yes | Expiry of the option, unix seconds.<br>_min: `0.0`_ |
| `instrument_name` | `string` | Yes |  |
| `option_settlement_pnl` | `string` (decimal) \| `null` | Yes | USD profit or loss from the settlement: settlement value minus the position's average cost including fees times amount. `null` when no closing balance row exists for the settlement (settled before balance history was recorded). |
| `option_settlement_pnl_excl_fees` | `string` (decimal) \| `null` | Yes | Same as `option_settlement_pnl` but against the average price excluding fees. |
| `settlement_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `settlement_value` | `string` (decimal) | Yes | Crystallized cash value = intrinsic value * amount. |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `OracleSignatureDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `signatures` | array<`string`> | Yes |  |
| `signers` | array<[`Address`](#address)> | Yes |  |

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

### `OrderActionDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `asset_address` | `string` | Yes |  |
| `asset_sub_id` | `string` | Yes |  |
| `desired_amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `is_bid` | `boolean` | Yes |  |
| `limit_price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `recipient_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `worst_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |

### `OrderActionInputData`

The `Action` envelope a debug route rebuilt from the request inputs, plus its decoded action data — i.e. what the signature commits to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | [`OrderActionDataResponse`](#orderactiondataresponse) | Yes |  |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `module` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `owner` | `string` | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `OrderCreatedResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `order` | [`Order`](#order) | Yes |  |
| `trades` | array<[`Trade`](#trade)> | Yes |  |

### `OrderDebugResponse`

Debug-route payload for one rebuilt action: the EIP-712 hashes plus the action input fields.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes | EIP-712 struct hash of the `Action`: `keccak256(abi.encode(action_typehash, …, encoded_data_hashed, …))`. |
| `action_typehash` | `string` | Yes | `ACTION_TYPEHASH` — keccak of the `Action` struct type string; invariant across deployments. |
| `domain_separator` | `string` | Yes | EIP-712 domain separator of the Matching contract for this deployment. |
| `encoded_data` | `string` | Yes | ABI-encoded, module-specific action payload (the `data` bytes), 0x-hex. |
| `encoded_data_hashed` | `string` | Yes | `keccak256(encoded_data)` — the value packed into the struct hash. |
| `expected_signer` | `string` | Yes | The signer the signature is checked against. |
| `input_data` | [`OrderActionInputData`](#orderactioninputdata) | Yes | The rebuilt `Action` envelope and its decoded module-specific `data`. |
| `module` | `string` | Yes | Per-action module contract address bound into the signed struct. |
| `owner` | `string` | Yes | Wallet that owns the subaccount the action applies to. |
| `recovered_signer` | `string` \| `null` | No | null on the debug routes (no signature is checked there); on a signature-mismatch error this is the address actually recovered. |
| `typed_data_hash` | `string` | Yes | Final EIP-712 digest the client signs: `keccak256(0x1901 \|\| domain_separator \|\| action_hash)`. |

### `OrderQuoteRequest`

Parameters for `public/order_quote` and `private/order_quote`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes | Order direction |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes | Instrument name |
| `is_atomic_signing` | `boolean` | No | _default: `false`_ |
| `label` | `string` | No | _default: `""`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` | No | _default: `false`_ |
| `nonce` | `string` | Yes | Nonce. |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` | No | _default: `false`_ |
| `referral_code` | `string` | No | _default: `""`_ |
| `reject_post_only` | `boolean` | No | _default: `true`_ |
| `reject_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |
| `signature` | `string` | Yes | Ethereum signature of the order. |
| `signature_expiry_sec` | `integer` (int64) | Yes | Signature expiry (unix seconds). |
| `signer` | `string` | Yes | Owner wallet or session key that signed the order. |
| `subaccount_id` | `integer` (int64) | Yes | Subaccount ID |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No |  |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No |  |

### `OrderQuoteResponse`

Estimated fill price, fees, and resulting margin for a proposed order — a non-binding dry-run. All price, fee, and margin fields are decimal strings.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `estimated_fee` | `string` | Yes |  |
| `estimated_fill_amount` | `string` | Yes |  |
| `estimated_fill_price` | `string` | Yes |  |
| `estimated_order_status` | [`OrderStatus`](#orderstatus) | Yes |  |
| `estimated_realized_pnl` | `string` | Yes |  |
| `estimated_realized_pnl_excl_fees` | `string` | Yes |  |
| `invalid_reason` | `string` \| `null` | No |  |
| `is_valid` | `boolean` | Yes |  |
| `max_amount` | `string` \| `null` | No |  |
| `post_initial_margin` | `string` | Yes |  |
| `post_liquidation_price` | `string` \| `null` | No |  |
| `pre_initial_margin` | `string` | Yes |  |
| `suggested_max_fee` | `string` | Yes |  |

### `OrderStatus`

- **Type:** `string` (enum)
- **Allowed values:** `"open"`, `"filled"`, `"rejected"`, `"cancelled"`, `"expired"`, `"untriggered"`, `"algo_active"`

### `OrderType`

- **Type:** `string` (enum)
- **Allowed values:** `"limit"`, `"market"`

### `PaginatedBlockTradesResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `block_trades` | array<[`BlockTradeHistoryResponse`](#blocktradehistoryresponse)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |

### `PaginatedOrdersResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `orders` | array<[`Order`](#order)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `PaginatedTradesResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `trades` | array<[`TradeHistoryResponse`](#tradehistoryresponse)> | Yes |  |

### `PaginatedVaultActionHistory`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `events` | array<[`PublicVaultActionResponse`](#publicvaultactionresponse)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PaginatedVaultRequestHistory`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `actions` | array<[`VaultActionResponse`](#vaultactionresponse)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `wallet` | `string` | Yes |  |

### `Pagination`

Response envelope for paginated RPCs.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `count` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `num_pages` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PendingDepositBridgeOrigin`

Where a deposit came from. Named apart from `DepositBridgeOrigin` because schemars shares one namespace and would emit an order-dependent `BridgeOrigin2`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `bridge_id` | `string` | Yes | Unique with `rail`; changes if a registered source tx is replaced, so key on `provider_transfer_id` when present. |
| `bridge_status` | `string` | Yes | `registered` (reported by the client, not yet confirmed by its rail) `submitted` (in flight) `delivered` (landed on the destination chain) `matched` (joined to the L1 deposit) `failed` (the bridge could not fill - nothing reached the escrow) `refunded` (the bridge sent the funds back on the source chain - nothing reached the escrow) `expired` (unresolved past `expires_at_ms`; check the source chain) `unmatched` (delivered, but not credited within 24h; contact support) |
| `delivered_at_ms` | `integer` (int64) \| `null` | No |  |
| `deposit_address` | `string` | Yes | The escrow the bridge delivers to. |
| `expected_amount` | `string` | Yes | Quoted amount expected to land, in `token` units (estimated until quoted); `receiving_amount` once delivered. |
| `expires_at_ms` | `integer` (int64) | Yes | When a still-`registered` or `submitted` bridge will be marked `expired`. |
| `provider_transfer_id` | `string` \| `null` | No | The provider's own id for the bridge (Li.Fi: the quote's `transactionId`; LayerZero: the message `guid`; CCIP: the `messageId`), stable through its lifecycle. |
| `rail` | `string` | Yes | Bridge protocol: `lifi`, `layerzero` or `ccip`. |
| `receiving_amount` | `string` \| `null` | No | What actually arrived, or was refunded, in `receiving_token`'s native units, as a decimal string. |
| `receiving_token` | `string` \| `null` | No |  |
| `receiving_tx_hash` | `string` \| `null` | No | The bridge's delivery transaction on the destination chain. When `refunded`, the refund transaction on the source chain. |
| `source_address` | `string` \| `null` | No | Their wallet on that chain, lower-cased; absent when the rail gave none. |
| `source_chain_id` | `integer` (uint64) | Yes | Chain the user sent from.<br>_min: `0.0`_ |
| `source_tx_hash` | `string` | Yes | Their transaction on that chain. |
| `substatus` | `string` | Yes | The rail's detail, or `TOKEN_MISMATCH` when the escrow cannot credit the token. |
| `token` | `string` | Yes | The ERC20 expected to land in the escrow. |

### `PendingDepositEntry`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_id` | `integer` (uint64) \| `null` | No | Per-queue id assigned by the `OnchainActionManager`. Absent while `bridging`.<br>_min: `0.0`_ |
| `action_type` | `string` | Yes | `Deposit` (existing subaccount) or `DepositToNewSubaccount` |
| `amount` | `string` \| `null` | No | Amount in the asset's native ERC-20 units, as a decimal string. While `bridging`, the estimated `bridge_to_l1.expected_amount` until the bridge delivers, then what it delivered. A refunded bridge keeps the estimate. |
| `asset` | `string` | Yes |  |
| `below_min_deposit` | `boolean` | Yes | Below the asset's minimum deposit: the whole amount went to the security module and nothing was credited. |
| `block_number` | `integer` (uint64) \| `null` | No | _min: `0.0`_ |
| `bridge_to_l1` | [`PendingDepositBridgeOrigin`](#pendingdepositbridgeorigin) \| `null` | No | Where a bridged deposit came from; absent for a plain L1 deposit or a bridge sent without Derive's integrator code. |
| `deposit_type` | `string` | Yes | `standard` or `direct`. |
| `log_index` | `integer` (uint64) \| `null` | No | _min: `0.0`_ |
| `manager_id` | `integer` (uint32) | Yes | Manager of the new subaccount; `0` for existing-subaccount deposits.<br>_min: `0.0`_ |
| `status` | `string` | Yes | `bridging` (a bridge not yet recorded on L1; its detail is `bridge_to_l1.bridge_status`) `detected` (transfer seen at the tip, pre-confirmation) `below_min` (not swept yet: the deposit address holds less than the asset's minimum deposit; swept once a later deposit brings it over the minimum) `pending` (escrow swept, awaiting confirmation) `confirmed` (sweep tx past the confirmation range) `reverted` (the sweep reorged out — or uncreditable: no valid destination exists) |
| `subaccount_id` | `integer` (int64) | Yes | Credited subaccount; `0` for new-subaccount deposits. |
| `timestamp` | `integer` (int64) | Yes | Milliseconds when the tracker first picked up the deposit - approximates the block timestamp of `block_number`. Shared by all of a deposit's entries. While `bridging`, the bridge's source transaction time. |
| `tx_hash` | `string` \| `null` | No | The L1 deposit. Absent while `bridging`: key a bridging entry on `bridge_to_l1` (see `bridge_id`), since it gains `tx_hash`/`log_index` once the sweeper records the deposit. |
| `updated_at_ms` | `integer` (int64) | Yes |  |

### `PerformanceResolution`

Quantization of the hourly samples, requested by the caller.

- **Type:** `string` (enum)
- **Allowed values:** `"1h"`, `"8h"`, `"24h"`, `"1wk"`

### `PerpDetails`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `aggregate_funding` | `string` | Yes |  |
| `funding_rate` | `string` | Yes |  |
| `index` | `string` | Yes |  |
| `max_rate_per_hour` | `string` | Yes |  |
| `min_rate_per_hour` | `string` | Yes |  |
| `srm_perp_margin_requirements` | [`SrmPerpMarginRequirements`](#srmperpmarginrequirements) \| `null` | No | Null when no SRM in the instrument's risk universe prices its currency. |

### `PerpFeedDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `confidence` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `deadline` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signatures` | [`OracleSignatureDataResponse`](#oraclesignaturedataresponse) | Yes |  |
| `spot_diff_value` | `string` | Yes |  |
| `timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `type` | `string` | Yes |  |

### `PerpImpactTwapResult`

TWAPs of the perp mid, ask impact and bid impact prices minus spot.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `ask_impact_diff_twap` | `string` | Yes |  |
| `bid_impact_diff_twap` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `mid_price_diff_twap` | `string` | Yes |  |

### `PerpSettlementEventResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) | Yes |  |
| `batch_uuid` | `string` | Yes | UUID of the settlement batch; a settlement in a reverted or errored batch reflects that status. |
| `funding` | `string` | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `pnl` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (int64) | Yes |  |
| `tx_hash` | `string` \| `null` | No |  |

### `PerpSettlementHistoryResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `events` | array<[`PerpSettlementEventResponse`](#perpsettlementeventresponse)> | Yes |  |
| `pagination` | [`Pagination`](#pagination) | Yes |  |

### `PollQuotesRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `quote_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

### `PollRfqsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `from_timestamp` | `integer` (int64) | No | _default: `0`_ |
| `page` | `integer` (uint64) | No | _default: `1`, min: `0.0`_ |
| `page_size` | `integer` (uint64) | No | _default: `20`, min: `0.0`_ |
| `rfq_id` | `string` \| `null` | No | _default: `null`_ |
| `rfq_subaccount_id` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `status` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `to_timestamp` | `integer` (int64) | No | _default: `9223372036854775807`_ |

### `Position`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` | Yes |  |
| `amount_step` | `string` | Yes |  |
| `average_price` | `string` | Yes |  |
| `average_price_excl_fees` | `string` | Yes |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `cumulative_funding` | `string` | Yes |  |
| `delta` | `string` | Yes |  |
| `gamma` | `string` | Yes |  |
| `index_price` | `string` | Yes |  |
| `initial_margin` | `string` | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `instrument_type` | [`AssetType`](#assettype) | Yes |  |
| `leverage` | `string` \| `null` | No |  |
| `liquidation_price` | `string` \| `null` | No |  |
| `maintenance_margin` | `string` | Yes |  |
| `mark_price` | `string` | Yes |  |
| `mark_value` | `string` | Yes |  |
| `net_settlements` | `string` | Yes |  |
| `open_orders_margin` | `string` | Yes | Uses the same params as `initial_margin`: the manager's, even for a subaccount with a delayed-liquidation override, unless `public/margin_watch` asks for the override. |
| `pending_funding` | `string` | Yes |  |
| `realized_pnl` | `string` | Yes |  |
| `realized_pnl_excl_fees` | `string` | Yes |  |
| `theta` | `string` | Yes |  |
| `total_fees` | `string` | Yes |  |
| `unrealized_pnl` | `string` | Yes |  |
| `unrealized_pnl_excl_fees` | `string` | Yes |  |
| `vega` | `string` | Yes |  |

### `PricedLegParamsAndResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `direction` | [`Direction`](#direction) | Yes |  |
| `instrument_name` | `string` | Yes |  |
| `price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |

### `PrivateChangeSubaccountLabelResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `label` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateGetAccountResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancel_on_disconnect` | `boolean` | Yes |  |
| `creation_timestamp_sec` | `integer` (uint64) \| `null` | No | _min: `0.0`_ |
| `fallback_subaccount_id` | `integer` (uint64) | Yes | Subaccount that receives deposits whose requested destination is unusable — unknown manager id, or the per-wallet subaccount cap already reached. Allocated with the account, and always in the fallback risk universe (id 0).<br>_min: `0.0`_ |
| `fee_info` | [`AccountFeeInfo`](#accountfeeinfo) | Yes |  |
| `is_rfq_maker` | `boolean` | Yes |  |
| `per_endpoint_tps` | map<`string`, `integer` (uint16)> | Yes |  |
| `referral_code` | `string` \| `null` | No |  |
| `subaccount_ids` | array<`integer` (uint64)> | Yes |  |
| `wallet` | `string` | Yes |  |
| `websocket_matching_tps` | `integer` (uint16) | Yes | _min: `0.0`_ |
| `websocket_non_matching_tps` | `integer` (uint16) | Yes | _min: `0.0`_ |
| `websocket_option_tps` | `integer` (uint16) | Yes | _min: `0.0`_ |
| `websocket_perp_tps` | `integer` (uint16) | Yes | _min: `0.0`_ |
| `whitelisted_recipients` | array<`string`> | Yes | Recipients that session keys may withdraw or transfer ERC-20s to. The owner and `Admin`-scoped session keys bypass this list. |

### `PrivateGetCollateralsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `collaterals` | array<[`Collateral`](#collateral)> | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateGetMarginRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `is_delayed_liquidation` | `boolean` | No | `true` margins under the subaccount's delayed-liquidation override, as order checks do. Rejected for a subaccount without one.<br>_default: `false`_ |
| `simulated_collateral_changes` | array<[`SimulatedCollateralRequest`](#simulatedcollateralrequest)> \| `null` | No | Optional collateral deltas to simulate deposits / withdrawals / spot trades. |
| `simulated_position_changes` | array<[`SimulatedPositionRequest`](#simulatedpositionrequest)> \| `null` | No | Optional position deltas to simulate perp / option trades. |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateGetPositionsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `positions` | array<[`Position`](#position)> | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateGetSubaccountsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_ids` | array<`integer` (uint64)> | Yes |  |
| `wallet` | `string` | Yes |  |

### `PrivateLiquidateRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `liquidate_subaccount_id` | `integer` (uint64) | Yes | Subaccount being liquidated.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `percent_of_acc` | `string` (decimal) | Yes | Fraction of the account to liquidate (`"1.0"` = 100%), decimal string or JSON number. Must be a whole percent, i.e. a multiple of `"0.01"`. |
| `price_limit` | `string` (decimal) | Yes | Max total cash paid for the filled portion; negative is a minimum payout in insolvent auctions. `"0"` opts out. Decimal string or JSON number. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | Bidder subaccount.<br>_min: `0.0`_ |

### `PrivateLiquidateResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateSessionKeysResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `public_session_keys` | array<[`SessionKey`](#sessionkey)> | Yes |  |

### `PrivateSetSessionKeyResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `ip_whitelist` | array<`string`> | Yes |  |
| `label` | `string` \| `null` | No |  |
| `offchain_scopes` | array<`string`> | Yes |  |
| `protocol_scopes` | array<`string`> | Yes |  |
| `public_session_key` | `string` | Yes |  |
| `subaccount_ids` | array<`integer` (uint64)> | Yes | Subaccounts the key may act on. Empty/omitted request (all subaccounts) is expanded to the wallet's current subaccount list. |

### `PrivateTransferSpotExternalRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Transfer amount in units of the asset, as a decimal string (e.g. `"1.5"`) or JSON number. |
| `asset_name` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. Must cover both the transfer fee and any subaccount-creation fee. |
| `new_subaccount_manager` | `integer` (uint32) | Yes | Manager id for the new subaccount when `to_subaccount_id == 0`.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `recipient_address` | `string` | Yes | Owner of the destination account/subaccount. Must not be the sender's own wallet; use `private/transfer_spot` for that. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `sub_id` | `integer` (uint128) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to_subaccount_id` | `integer` (uint64) | Yes | Recipient's existing destination subaccount. `0` → create a new subaccount for `recipient_address` under `new_subaccount_manager`.<br>_min: `0.0`_ |

### `PrivateTransferSpotExternalResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateTransferSpotRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Transfer amount in units of the asset, as a decimal string (e.g. `"1.5"`) or JSON number. |
| `asset_name` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `new_subaccount_manager` | `integer` (uint32) | Yes | Non-zero → create a new sender-owned subaccount under this manager id.<br>_min: `0.0`_ |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `sub_id` | `integer` (uint128) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to_subaccount_id` | `integer` (uint64) | Yes | Existing destination subaccount. Ignored when `new_subaccount_manager != 0`.<br>_min: `0.0`_ |

### `PrivateTransferSpotResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateWithdrawRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount_in_underlying` | `string` | Yes |  |
| `asset_name` | `string` | Yes |  |
| `force_batch` | `boolean` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `nonce` | `string` | Yes |  |
| `recipient` | `string` \| `null` | No | L1 address the funds are paid out to. Defaults to the subaccount's owner wallet when omitted.<br>Owners and all-subaccount admin keys may withdraw to any recipient. All other session keys may only withdraw to: - owner wallet, or - address in `whitelisted_recipients`<br>_default: `null`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PrivateWithdrawResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `ProgramResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `asset_types` | array<`string`> | Yes |  |
| `currencies` | array<`string`> | Yes |  |
| `end_timestamp` | `integer` (int64) | Yes |  |
| `min_notional` | `string` | Yes |  |
| `name` | `string` | Yes |  |
| `rewards` | map<`string`, `string`> | Yes |  |
| `start_timestamp` | `integer` (int64) | Yes |  |

### `ProtocolVault`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `closed` | `boolean` | Yes |  |
| `config` | [`VaultConfig`](#vaultconfig) | Yes |  |
| `global_hwm` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `last_fee_settled_at_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `protocol_fee_share_bps` | `integer` (uint16) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `total_shares` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |

### `PublicExecuteQuoteDebugRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nonce` | `string` | Yes |  |
| `quote_id` | `string` (uuid) | Yes | UUID v4 string |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PublicGetBlockProposalRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `proposal_id` | `string` (uuid) | Yes | UUID v4 string |

### `PublicGetBlockProposalsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` \| `null` | No | Returns only the proposals of this currency (e.g. `ETH`). |

### `PublicGetLiveAuctionsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `auctions` | array<[`LiveAuction`](#liveauction)> | Yes |  |

### `PublicGetMarginRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `margin_type` | `string` | Yes | `SM` (standard margin) or `PM2` (portfolio margin). |
| `market` | `string` \| `null` | No | Currency the manager must cover; required for PM2.<br>_default: `null`_ |
| `simulated_collateral_changes` | array<[`SimulatedCollateralRequest`](#simulatedcollateralrequest)> \| `null` | No | Optional collateral deltas to simulate deposits / withdrawals / spot trades. |
| `simulated_collaterals` | array<[`SimulatedCollateralRequest`](#simulatedcollateralrequest)> | Yes | Collaterals of the simulated portfolio. |
| `simulated_position_changes` | array<[`SimulatedPositionRequest`](#simulatedpositionrequest)> \| `null` | No | Optional position deltas to simulate perp / option trades. |
| `simulated_positions` | array<[`SimulatedPositionRequest`](#simulatedpositionrequest)> | Yes | Positions of the simulated portfolio. |

### `PublicGetSubaccountsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | [`Address`](#address) | Yes |  |

### `PublicGetWalletRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PublicGetWalletResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `wallet` | `string` | Yes |  |

### `PublicGetWalletsFromSessionKeyResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallets` | array<`string`> | Yes |  |

### `PublicMarginWatchResponse`

Result of `public/margin_watch`: the margin state a liquidation watcher needs, under the subaccount's manager's params, or its delayed-liquidation override when the request asks for it.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `collaterals` | array<[`Collateral`](#collateral)> | Yes |  |
| `currency` | array<`string`> | Yes |  |
| `has_delayed_liquidation` | `boolean` | Yes | `true` when the subaccount has a delayed-liquidation override. |
| `initial_margin` | `string` | Yes |  |
| `is_delayed_liquidation` | `boolean` | Yes | `true` when the margins above use the delayed-liquidation override. |
| `maintenance_margin` | `string` | Yes | Below zero the subaccount is flagged for liquidation. |
| `margin_type` | `string` | Yes |  |
| `positions` | array<[`Position`](#position)> | Yes |  |
| `regular_margin_flagged_sec` | `integer` (uint64) \| `null` | No | Unix seconds at which a subaccount with a delayed-liquidation override was first seen below its manager's maintenance margin. Its grace period before liquidation counts from here. Null otherwise.<br>_min: `0.0`_ |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_value` | `string` | Yes |  |
| `valuation_timestamp` | `integer` (int64) | Yes | Unix seconds at which margin and MtM were computed. |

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

### `PublicSendQuoteDebugRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nonce` | `string` | Yes |  |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `PublicTradesResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `trades` | array<[`SettledTrade`](#settledtrade)> | Yes |  |

### `PublicVaultActionResponse`

A vault action at the aggregate, vault level. Per-holder position details (entry/exit price, before/after balances) are omitted — those are available on the private endpoints. Monetary fields (share price, NAV, high-water marks) are decimal strings.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `curator_shares_minted` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `event_ts` | `integer` (int64) | Yes | Timestamp of this event (ms). |
| `event_type` | `string` | Yes | "vault_deposit" \| "vault_withdraw" \| "vault_force_withdraw". |
| `holder` | `string` | Yes |  |
| `management_shares_minted` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nav` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `new_high_water_mark` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `old_high_water_mark` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `operation_uuid` | `string` | Yes |  |
| `performance_shares_minted` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `protocol_shares_minted` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `share_price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `shares_delta` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `status` | `string` | Yes | While the action is in the queue, one of: "enqueued" \| "sequencer_applied" \| "user_cancel" \| "curator_reject" \| "protocol_reject" \| "expired".<br>Once the action is in the protocol, the status takes on `BatchStatus` values: "Batching" \| "Executing" \| "Da" \| "Proving" \| "Settling" \| "Settled" or an error. |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `total_shares` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |

### `PublicWithdrawDebugRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount_in_underlying` | `string` | Yes |  |
| `asset_name` | `string` | Yes |  |
| `force_batch` | `boolean` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Maximum sequencer fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `nonce` | `string` | Yes |  |
| `recipient` | `string` \| `null` | No | L1 address the funds are paid out to. Defaults to the subaccount's owner wallet when omitted — matching what `private/withdraw` reconstructs.<br>_default: `null`_ |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `Quote`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No | Settlement batch status (only for executed quotes). |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) | Yes |  |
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
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `tx_hash` | `string` \| `null` | No | Blockchain transaction hash (only for executed quotes). |

### `QuoteExecuteDebugResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes |  |
| `encoded_data` | `string` | Yes |  |
| `encoded_data_hashed` | `string` | Yes |  |
| `encoded_legs` | `string` | Yes |  |
| `legs_hash` | `string` | Yes |  |
| `typed_data_hash` | `string` | Yes |  |

### `QuoteExecuteResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) | Yes |  |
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
| `rfq_filled_pct` | `string` (decimal) | Yes | Cumulative fraction of the RFQ filled after this execution, as a decimal string (e.g. `"0.5"` = 50% filled). |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `QuoteGetResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `quotes` | array<[`Quote`](#quote)> | Yes |  |

### `QuotePollResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `quotes` | array<[`PublicQuote`](#publicquote)> | Yes |  |

### `QuoteReplaceResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_quote` | [`Quote`](#quote) | Yes |  |
| `create_quote_error` | [`RPCError`](#rpcerror) \| `null` | No |  |
| `quote` | [`Quote`](#quote) \| `null` | No |  |

### `QuoteSendDebugResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes |  |
| `encoded_data` | `string` | Yes |  |
| `encoded_data_hashed` | `string` | Yes |  |
| `typed_data_hash` | `string` | Yes |  |

### `RFQCancelReason`

- **Type:** `string` (enum)
- **Allowed values:** `""`, `"user_request"`, `"insufficient_margin"`, `"signed_max_fee_too_low"`, `"mmp_trigger"`, `"cancel_on_disconnect"`, `"session_key_deregistered"`, `"subaccount_withdrawn"`, `"rfq_no_longer_open"`, `"compliance"`, `"validation_failed"`

### `RFQGetResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `rfqs` | array<[`Rfq`](#rfq)> | Yes |  |

### `RFQPollResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `rfqs` | array<[`PublicRfq`](#publicrfq)> | Yes |  |

### `RFQStatus`

- **Type:** `string` (enum)
- **Allowed values:** `"open"`, `"filled"`, `"cancelled"`, `"expired"`

### `RPCError`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `code` | `integer` (int64) | Yes |  |
| `data` | `string` \| `null` | No |  |
| `message` | `string` | Yes |  |

### `RateFeedDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `confidence` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `deadline` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `rate` | `string` | Yes |  |
| `signatures` | [`OracleSignatureDataResponse`](#oraclesignaturedataresponse) | Yes |  |
| `timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `RateLimitInfo`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `consumedPoints` | `integer` (int64) | Yes | Total consumed points. |
| `isFirstInDuration` | `boolean` | Yes | Whether it's the first request in this duration window. |
| `msBeforeNext` | `integer` (uint64) | Yes | Milliseconds before the next request is allowed (0 if none).<br>_min: `0.0`_ |
| `remainingPoints` | `integer` (int64) | Yes | Number of remaining points (tokens). |

### `RateLimitResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `remaining_connections` | [`RateLimitInfo`](#ratelimitinfo) \| `null` | No | Remaining WebSocket connection allowance for this account, present only on WebSocket connections. |
| `remaining_matching` | [`RateLimitInfo`](#ratelimitinfo) | Yes |  |
| `remaining_non_matching` | [`RateLimitInfo`](#ratelimitinfo) | Yes |  |
| `remaining_per_endpoint` | map<`string`, [`RateLimitInfo`](#ratelimitinfo)> | Yes |  |

### `ReferralPerformanceByInstrumentType`

Referral performance for one `(role, currency, instrument_type)` bucket.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `builder_fee` | `string` | Yes |  |
| `fee_reward` | `string` | Yes |  |
| `notional_volume` | `string` | Yes |  |
| `referred_fee` | `string` | Yes |  |
| `unique_traders_referred` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `Referrer`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `receiving_wallet` | `string` \| `null` | No |  |
| `referral_code` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

### `RegionStatus`

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`, `"geoblocked"`

### `RegionStatusResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `country` | `string` | Yes | Two-letter country code of the caller's IP. |
| `ip` | `string` | Yes | Caller's IP address, as the exchange sees it. |
| `status` | [`RegionStatus`](#regionstatus) | Yes |  |

### `RegisterBridgeDepositParams`

What the client sent and was quoted.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `bridge_token` | `string` | Yes | The ERC20 the bridge delivers on the destination chain. |
| `bridge_token_decimals` | `integer` (uint8) | Yes | `bridge_token`'s decimals.<br>_min: `0.0`_ |
| `deposit_address` | `string` | Yes | One of the wallet's escrows, from `public/register_deposit_address`. |
| `expected_amount` | `string` | Yes | What will arrive, in `bridge_token`'s native units, as a decimal string (Li.Fi: `estimate.toAmount`; LayerZero: `amountReceivedLD`; CCIP: the amount sent). |
| `provider_transfer_id` | `string` \| `null` | No | The provider's own id for the transfer, kept if the source transaction is sped up or replaced. Li.Fi: the quote's `transactionId`, optional. LayerZero: the message `guid`; CCIP: the `messageId`. Both required.<br>_default: `null`_ |
| `rail` | `string` | Yes | Bridge protocol: `lifi`, `layerzero` or `ccip`. |
| `source_chain_id` | `integer` (uint64) | Yes | EVM chain the bridge was sent from.<br>_min: `0.0`_ |
| `source_token` | `string` | Yes | The ERC20 sent on the source chain; the zero address for the chain's gas token. |
| `source_tx_hash` | `string` | Yes | The bridge transaction on that chain. |
| `tool` | `string` \| `null` | No | The route the provider chose (Li.Fi: the quote's `tool`). Internal only.<br>_default: `null`_ |
| `wallet` | `string` | Yes | The session's wallet. |

### `RegisterDepositAddressParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `manager_id` | `integer` (uint32) \| `null` | No | Manager the deposit routes under. Required (non-zero) when creating a new subaccount (`subaccount_id` omitted or 0); must be 0 or omitted for an existing subaccount — it salts the deposit address, so a nonzero value would mint a distinct escrow for the same destination.<br>_default: `null`, min: `0.0`_ |
| `subaccount_id` | `integer` (int64) | No | _default: `0`_ |
| `wallet` | `string` | Yes | Wallet address to watch for deposits. |

### `RegisterDepositAddressResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `deposit_address` | `string` | Yes |  |
| `manager_id` | `integer` (uint32) \| `null` | No | _min: `0.0`_ |
| `subaccount_id` | `integer` (int64) \| `null` | No |  |
| `wallet` | `string` | Yes |  |

### `RegisterWithdrawAddressParams`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `chain_id` | `integer` (uint64) | Yes | Destination chain: a key of the route file's `withdraw_forwarding` section. Solana is 101 (devnet 103); every other chain is EVM.<br>_min: `0.0`_ |
| `recipient` | `string` | Yes | Destination address. On an EVM chain it must be `wallet`. On Solana, a base58 wallet address (not a token or program-derived account). |
| `wallet` | `string` | Yes | The account wallet. |

### `RegisterWithdrawAddressResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `chain_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `recipient` | `string` | Yes | `0x` bytes32 the factory forwards to. |
| `recipient_display` | `string` | Yes | `recipient` normalised: checksummed on EVM, base58 on Solana. |
| `routes` | array<[`ForwardedToken`](#forwardedtoken)> | Yes | The tokens this address forwards. |
| `withdraw_address` | `string` | Yes | Withdraw a forwarded token to this Ethereum address to send it on to `recipient` on `chain_id`. |

### `RejectDepositRequestRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `reason` | `string` \| `null` | No | Optional human-readable reason for the rejection.<br>_default: `null`_ |
| `request_id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The vault's subaccount ID; the caller must be the vault's curator.<br>_min: `0.0`_ |

### `ReplaceOrderRequest`

`private/replace` parameters: a `private/order` payload plus the cancel-target fields (`order_id_to_cancel`, `nonce_to_cancel`, `expected_filled_amount`).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `algo_duration_sec` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_num_slices` | `integer` (int32) \| `null` | No | _default: `null`_ |
| `algo_type` | [`AlgoType`](#algotype) \| `null` | No | _default: `null`_ |
| `amount` | `string` (decimal) | Yes | Order amount in units of the base, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `client` | `string` \| `null` | No | _default: `null`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_filled_amount` | `string` (decimal) \| `null` | No | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted<br>_default: `null`_ |
| `extra_fee` | `string` (decimal) \| `null` | No | Optional builder fee for the whole order, in USDC, as a decimal string or JSON number. Each fill pays its pro-rata share. Defaults to zero.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes |  |
| `is_atomic_signing` | `boolean` \| `null` | No | _default: `null`_ |
| `label` | `string` \| `null` | No | _default: `null`_ |
| `limit_price` | `string` (decimal) | Yes | Limit price in quote currency, as a decimal string (e.g. `"3100.5"`) or a JSON number. |
| `max_fee` | `string` (decimal) | Yes | Max fee per unit of volume in quote currency, as a decimal string or a JSON number. |
| `mmp` | `boolean` \| `null` | No | Tags the order for market maker protection. Only tagged orders are cancelled by cancel on disconnect.<br>_default: `null`_ |
| `nonce` | `string` | Yes |  |
| `nonce_to_cancel` | `string` \| `null` | No | _default: `null`_ |
| `order_id_to_cancel` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `order_type` | [`OrderType`](#ordertype) | No | _default: `"limit"`_ |
| `reduce_only` | `boolean` \| `null` | No | _default: `null`_ |
| `referral_code` | `string` \| `null` | No | _default: `null`_ |
| `reject_post_only` | `boolean` \| `null` | No | _default: `null`_ |
| `reject_timestamp` | `integer` (int64) \| `null` | No | _default: `null`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `time_in_force` | [`TimeInForce`](#timeinforce) | No | _default: `"gtc"`_ |
| `trigger_price` | `string` (decimal) \| `null` | No | Trigger price as a decimal string or JSON number; omit for non-trigger orders.<br>_default: `null`_ |
| `trigger_price_type` | [`TriggerPriceType`](#triggerpricetype) \| `null` | No | _default: `null`_ |
| `trigger_type` | [`TriggerType`](#triggertype) \| `null` | No | _default: `null`_ |

### `ReplaceOrderResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_order` | [`Order`](#order) | Yes |  |
| `create_order_error` | [`RPCError`](#rpcerror) \| `null` | No | _default: `null`_ |
| `order` | [`Order`](#order) \| `null` | No | _default: `null`_ |
| `trades` | array<[`Trade`](#trade)> \| `null` | No | _default: `null`_ |

### `ReplaceQuoteRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | No | _default: `false`_ |
| `nonce` | `string` | Yes |  |
| `nonce_to_cancel` | `string` \| `null` | No | _default: `null`_ |
| `quote_id_to_cancel` | `string` (uuid) \| `null` | No | Optional UUID v4 string<br>_default: `null`_ |
| `referral_code` | `string` | No | _default: `""`_ |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `RequestVaultDepositRequest`

Fields common to every signed vault action. They appear alongside each endpoint's action-specific parameters in the same request object.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Deposit amount in the vault's deposit asset, as a decimal string (e.g. `"1"`). |
| `deposit_spot_asset` | [`Address`](#address) | Yes |  |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `RequestVaultWithdrawRequest`

Fields common to every signed vault action. They appear alongside each endpoint's action-specific parameters in the same request object.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `nonce` | `string` | Yes |  |
| `shares_to_burn` | `string` (decimal) | Yes | Number of vault shares to burn, as a decimal string. |
| `signature` | `string` | Yes | 0x-prefixed hex of the 65-byte EOA signature. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | The subaccount the action is signed on; which subaccount applies depends on the specific method — see that method's reference.<br>_min: `0.0`_ |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `ResetMmpResponse`

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`

### `Rfq`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `ask_total_cost` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `bid_total_cost` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `cancel_reason` | [`RFQCancelReason`](#rfqcancelreason) | Yes |  |
| `counterparties` | array<[`Address`](#address)> \| `null` | No |  |
| `creation_timestamp` | `integer` (int64) | Yes |  |
| `filled_direction` | [`Direction`](#direction) \| `null` | No |  |
| `filled_pct` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `label` | `string` | Yes |  |
| `last_update_timestamp` | `integer` (int64) | Yes |  |
| `legs` | array<[`LegUnpricedParams`](#legunpricedparams)> | Yes |  |
| `mark_total_cost` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `max_total_cost` | `string` (decimal) \| `null` | Yes | The `max_total_cost` sent with the RFQ, as a decimal string, or null. It filters the best quote only. See `private/send_rfq`. |
| `min_total_cost` | `string` (decimal) \| `null` | Yes | The `min_total_cost` sent with the RFQ, as a decimal string, or null. It filters the best quote only. See `private/send_rfq`. |
| `partial_fill_step` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `status` | [`RFQStatus`](#rfqstatus) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |
| `total_cost` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `valid_until` | `integer` (int64) | Yes |  |
| `wallet` | [`Address`](#address) | Yes |  |

### `RfqGetBestQuoteRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | No | _default: `"buy"`_ |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `legs` | array<[`LegUnpricedParams`](#legunpricedparams)> | No | _default: `[]`_ |
| `rfq_id` | `string` (uuid) \| `null` | No | RFQ ID to get best quote for.<br>If not provided, will return estimates based on mark prices.<br>_default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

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

### `RfqLegResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `asset_address` | `string` | Yes |  |
| `asset_sub_id` | `string` | Yes |  |
| `price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |

### `RfqMakerActionDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `trades` | array<[`RfqLegResponse`](#rfqlegresponse)> | Yes |  |

### `RfqTakerActionDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `order_hash` | `string` | Yes | `keccak(abi.encode(maker_trades))` — the maker bundle hash the taker commits to. |

### `RiskUniverse`

One risk universe: its display metadata, managers (each with what it lets you trade and deposit), and the Security Module absorbing the universe's losses. The universe-first mirror of `public/get_all_currencies` — pick a universe, pick a manager in it, and the `manager_id` is what you pass when depositing to a new subaccount.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `description` | `string` \| `null` | No | Short description of the universe; null until set by the exchange. |
| `managers` | array<[`RiskUniverseManager`](#riskuniversemanager)> | Yes | The universe's managers (at most one Standard and one Portfolio), each with the instruments it risk-prices and the collaterals it accepts. |
| `name` | `string` \| `null` | No | Display name (e.g. "PRIME"), always uppercase; null until set by the exchange. |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `security_module` | [`SecurityModuleDetails`](#securitymoduledetails) | Yes |  |

### `RiskUniverseManager`

A manager and what a subaccount created under it can trade and hold.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `collaterals` | array<[`ManagerCollateral`](#managercollateral)> | Yes | Assets this manager accepts as deposit collateral. |
| `instruments` | array<`string`> | Yes | Live derivative asset names tradeable under this manager, sorted (e.g. "BTC-OPTION", "BTC-PERP"). An option entry names the family — fetch its individual listings via `public/get_all_instruments`. |
| `manager_id` | `integer` (uint32) | Yes | Pass this as `manager_id` when depositing to a new subaccount.<br>_min: `0.0`_ |
| `margin_type` | [`MarginType`](#margintype) | Yes |  |

### `ScoreBreakdown`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `coverage_score` | `string` | Yes |  |
| `holder_boost` | `string` | Yes |  |
| `quality_score` | `string` | Yes |  |
| `total_score` | `string` | Yes |  |
| `volume` | `string` | Yes |  |
| `volume_multiplier` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

### `SecurityModuleDetails`

The universe's Security Module: the subaccount whose funds absorb insolvent losses before any socialization within the universe.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cash_asset` | `string` | Yes | EIP-55 checksummed address of the universe's cash asset. |
| `cash_currency` | `string` | Yes | Currency of the cash asset (e.g. "USDC"). |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `SendBlockProposalRequest`

The caller's maker side of a block trade, signed as for `private/execute_block_trade`, and who can accept it.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `listed` | `boolean` | No | Whether the proposal is on the public list.<br>_default: `false`_ |
| `max_fee` | `string` (decimal) | Yes | Highest total fee this side pays, in USD. |
| `nonce` | `string` | Yes |  |
| `recipient_wallet` | [`Address`](#address) \| `null` | No | The only wallet that can see and accept the proposal. Not allowed with `listed`. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `SendQuoteRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `mmp` | `boolean` | No | _default: `false`_ |
| `nonce` | `string` | Yes |  |
| `referral_code` | `string` | No | _default: `""`_ |
| `rfq_id` | `string` (uuid) | Yes | UUID v4 string |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `SendRfqRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `counterparties` | array<`string`> \| `null` | No | _default: `null`_ |
| `extra_fee` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`LegUnpricedParams`](#legunpricedparams)> | Yes |  |
| `max_total_cost` | `string` (decimal) \| `null` | No | Highest total cost you accept when you execute as buyer (`direction: buy`). Optional decimal string (e.g. `"500"`) or JSON number.<br>Total cost is in USD for the full RFQ size, from your side of the trade. A positive cost means you pay. A negative cost means you receive.<br>`private/rfq_get_best_quote` and the `{subaccount_id}.best.quotes` channel skip quotes above this value. This is a quote filter only. `private/execute_quote` does not check it, and `private/poll_quotes` returns all quotes. Makers do not see this value.<br>_default: `null`_ |
| `min_total_cost` | `string` (decimal) \| `null` | No | Highest total cost you accept when you execute as seller (`direction: sell`). Optional decimal string (e.g. `"-180"`) or JSON number.<br>It uses the same sign as `max_total_cost`, so a sale that pays you has a negative cost. To set the smallest amount you will receive, send that amount as a negative number. For example, `-180` skips quotes that pay you less than 180. A positive value such as `180` skips only quotes that cost you more than 180.<br>It applies in the same places as `max_total_cost`. `private/execute_quote` does not check it. Makers do not see this value.<br>_default: `null`_ |
| `partial_fill_step` | `string` (decimal) | No | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"1"`_ |
| `referral_code` | `string` | No | _default: `""`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `SessionKey`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `ip_whitelist` | array<`string`> | Yes |  |
| `label` | `string` | Yes |  |
| `offchain_scopes` | array<`string`> | Yes | Off-chain scopes (read-tier capabilities). |
| `protocol_scopes` | array<`string`> | Yes | Protocol-level (on-chain authority) scopes. |
| `public_session_key` | `string` | Yes |  |
| `registered_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_ids` | array<`integer` (uint64)> | Yes | Subaccounts this key may act on. An empty stored value means "all subaccounts" and is expanded to the wallet's current subaccount list. |

### `SessionKeysRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `wallet` | `string` | Yes |  |

### `SetMmpConfigRequest`

`mmp_interval` and `mmp_frozen_time` are specified in milliseconds (rounded up to the nearest whole second).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `mmp_amount_limit` | `string` (decimal) | No | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `mmp_delta_limit` | `string` (decimal) | No | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted<br>_default: `"0"`_ |
| `mmp_frozen_time` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `mmp_interval` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `SetMmpConfigResponse`

Echoes the stored config: decimal-string limits, ms intervals.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes |  |
| `mmp_amount_limit` | `string` | Yes |  |
| `mmp_delta_limit` | `string` | Yes |  |
| `mmp_frozen_time` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `mmp_interval` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `SetSessionKeyActionDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `scopes` | array<`string`> | Yes | Protocol scope wire strings (e.g. `"trade:orderbook:all"`). |
| `session_key` | `string` | Yes |  |
| `subaccounts` | array<`integer` (uint64)> | Yes |  |

### `SetSessionKeyActionInputData`

The `Action` envelope a debug route rebuilt from the request inputs, plus its decoded action data — i.e. what the signature commits to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | [`SetSessionKeyActionDataResponse`](#setsessionkeyactiondataresponse) | Yes |  |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `module` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `owner` | `string` | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `SetSessionKeyDebugResponse`

Debug-route payload for one rebuilt action: the EIP-712 hashes plus the action input fields.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes | EIP-712 struct hash of the `Action`: `keccak256(abi.encode(action_typehash, …, encoded_data_hashed, …))`. |
| `action_typehash` | `string` | Yes | `ACTION_TYPEHASH` — keccak of the `Action` struct type string; invariant across deployments. |
| `domain_separator` | `string` | Yes | EIP-712 domain separator of the Matching contract for this deployment. |
| `encoded_data` | `string` | Yes | ABI-encoded, module-specific action payload (the `data` bytes), 0x-hex. |
| `encoded_data_hashed` | `string` | Yes | `keccak256(encoded_data)` — the value packed into the struct hash. |
| `expected_signer` | `string` | Yes | The signer the signature is checked against. |
| `input_data` | [`SetSessionKeyActionInputData`](#setsessionkeyactioninputdata) | Yes | The rebuilt `Action` envelope and its decoded module-specific `data`. |
| `module` | `string` | Yes | Per-action module contract address bound into the signed struct. |
| `owner` | `string` | Yes | Wallet that owns the subaccount the action applies to. |
| `recovered_signer` | `string` \| `null` | No | null on the debug routes (no signature is checked there); on a signature-mismatch error this is the address actually recovered. |
| `typed_data_hash` | `string` | Yes | Final EIP-712 digest the client signs: `keccak256(0x1901 \|\| domain_separator \|\| action_hash)`. |

### `SetSessionKeyRequest`

Request parameters for registering a scoped session key. Address fields are 0x-prefixed hex strings.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `ip_whitelist` | array<`string`> \| `null` | No |  |
| `label` | `string` \| `null` | No |  |
| `nonce` | `string` | Yes |  |
| `offchain_scopes` | array<`string`> | Yes | Off-chain scopes which are validated in backend only |
| `protocol_scopes` | array<`string`> | Yes | Scopes granted to the session key, validated by the protocol. Each is a string like `"trade:orderbook:all"`. |
| `public_session_key` | `string` | Yes | Session key address being authorized. |
| `signature` | `string` | Yes | 0x-prefixed hex, 65-byte r\|\|s\|\|v. |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `subaccount_ids` | array<`integer` (uint64)> \| `null` | No |  |
| `wallet` | `string` | Yes | Wallet the session key is being registered for. |

### `SettledTrade`

A settled trade returned by `public/get_trade_history`. Anonymized: no `order_id` or `label`. `wallet` is included since settled trades are visible on-chain.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No |  |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_rebate` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `extra_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `index_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `instrument_name` | `string` | Yes |  |
| `liquidity_role` | [`LiquidityRole`](#liquidityrole) | Yes |  |
| `mark_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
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
| `tx_hash` | `string` | Yes |  |
| `wallet` | `string` | Yes |  |

### `Severity`

- **Type:** `string` (enum)
- **Allowed values:** `"low"`, `"medium"`, `"high"`

### `SignedAction`

An Action bundled with its ECDSA signature (65 bytes: r||s||v).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action` | [`Action`](#action) | Yes | The signed action envelope. |
| `signature` | array<`integer` (uint8)> | Yes | 65-byte ECDSA signature (r\|\|s\|\|v). |

### `SignedBlockTradeSideRequest`

One party's side of a block trade, signed by that party.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | No | Broker fee for this side, in USD, paid to the owner of `referral_code`. It is not signed. The side's `max_fee` caps the total fee.<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Highest total fee this side pays, in USD, including `extra_fee`. |
| `nonce` | `string` | Yes |  |
| `referral_code` | `string` | No | _default: `""`_ |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `SignedTransferQuoteRequest`

Action info that needs to be signed by quoter or RFQ executor for a transfer. The quoter signs the legs hash + max fee; the executor signs the same legs hash + their own max fee.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes |  |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Maximum fee the signer authorises, in USD, as a decimal string (e.g. `"1.5"`) or a JSON number. |
| `nonce` | `string` | Yes |  |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `SimulateBlockTradeRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `direction` | [`Direction`](#direction) | Yes | This side's direction. The taker side trades opposite the maker side. |
| `extra_fee` | `string` (decimal) | No | Broker fee for this side, in USD.<br>_default: `"0"`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes | The agreed priced legs, the same on both sides. |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `SimulatedCollateralRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Collateral amount to simulate, as a decimal string or JSON number. |
| `asset_name` | `string` | Yes | Collateral ERC20 asset name (e.g. ETH, USDC, WSTETH). |

### `SimulatedPositionRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Position amount to simulate, as a decimal string or JSON number. |
| `entry_price` | `string` (decimal) \| `null` | No | Perps only: entry price to simulate against; mark price when omitted.<br>_default: `null`_ |
| `instrument_name` | `string` | Yes | Perp or option instrument name. |

### `SpotAssetEntry`

A spot asset and its per-universe risk: collateral discounts, lending, OI.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `address` | `string` | Yes | EIP-55 checksummed protocol asset address. |
| `erc20` | [`Erc20Details`](#erc20details) | Yes |  |
| `min_deposit_usd` | `string` | Yes |  |
| `name` | `string` | Yes | Registered asset name (e.g. "USDC", "USDC-NL"). |
| `universes` | array<[`SpotUniverse`](#spotuniverse)> | Yes |  |

### `SpotFeedDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `confidence` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `deadline` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `feed_source_type` | `string` \| `null` | No |  |
| `price` | `string` | Yes |  |
| `signatures` | [`OracleSignatureDataResponse`](#oraclesignaturedataresponse) | Yes |  |
| `timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `SpotPublicDetails`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `borrow_index` | `string` | Yes |  |
| `decimals` | `integer` (uint8) | Yes | _min: `0.0`_ |
| `supply_index` | `string` | Yes |  |
| `underlying_erc20_address` | `string` | Yes |  |

### `SpotUniverse`

Risk details for a single `(spot_asset, universe)` pair.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `lending` | [`LendingDetails`](#lendingdetails) \| `null` | No | Lending stats; null if the asset has no pool in this universe. |
| `oi` | [`OpenInterestStats`](#openintereststats) | Yes | Spot supply OI cap + current supply (for a lending asset, the current supply is the pool's total supplied collateral). |
| `pm2_im_discount` | `string` | Yes | PMRM2 collateral haircut ("0" if not collateralized). |
| `pm2_mm_discount` | `string` | Yes |  |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `srm_im_discount` | `string` | Yes | SRM collateral discount (cash asset "1"; non-collateral "0"). |
| `srm_mm_discount` | `string` | Yes |  |

### `SrmPerpMarginRequirements`

The SRM's perp margin rates for one `(currency, risk universe)`, and the leverage they imply.

PMRM purposefully does not have a mirror struct as the leverage depends heavily on the composition of the portfolio.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `im_perp_req` | `string` | Yes | Initial margin rate, as a fraction of perp notional. |
| `max_leverage` | `string` | Yes | `1 / im_perp_req`, rounded to 2 decimals. A zero `im_perp_req` scales the perp market out. It reports `"0"` here, not unbounded leverage. |
| `mm_perp_req` | `string` | Yes | Maintenance margin rate, as a fraction of perp notional. |

### `Subaccount`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `collaterals` | array<[`Collateral`](#collateral)> | Yes |  |
| `collaterals_initial_margin` | `string` | Yes |  |
| `collaterals_maintenance_margin` | `string` | Yes |  |
| `collaterals_value` | `string` | Yes |  |
| `currency` | array<`string`> | Yes |  |
| `failed_to_fetch` | `boolean` | Yes | `true` if this subaccount's portfolio could not be loaded; such subaccounts are returned as placeholders by `get_all_portfolios`. |
| `initial_margin` | `string` | Yes |  |
| `is_under_liquidation` | `boolean` | Yes |  |
| `label` | `string` | Yes |  |
| `maintenance_margin` | `string` | Yes |  |
| `manager_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `margin_type` | `string` | Yes |  |
| `mm_credits` | `string` | Yes | MM credit from universe loss-socialization events: the socialized USDC debit lands on cash in full, and `debit × (1 − write_down)` is added back to maintenance margin while the 6-hour write-down runs. Events this subaccount has not yet realized contribute their expected credit, with the current subaccount value standing in for the MtM at realization. Zero while under auction — the credit is cleared when liquidation starts. |
| `open_orders` | array<[`Order`](#order)> | Yes |  |
| `open_orders_margin` | `string` | Yes | Uses the manager's params, as `initial_margin` does, even for a subaccount with a delayed-liquidation override. Order checks use the override, so the two can differ. This is rare: an override usually loosens maintenance margin only, and this is an initial-margin figure. |
| `positions` | array<[`Position`](#position)> | Yes |  |
| `positions_initial_margin` | `string` | Yes |  |
| `positions_maintenance_margin` | `string` | Yes |  |
| `positions_value` | `string` | Yes |  |
| `projected_margin_change` | `string` | Yes | Change in `maintenance_margin` a minute past the account's next option expiry, once the options expiring by then settle into cash at today's forward. `maintenance_margin + projected_margin_change < 0` signals liquidation right after that expiry. Excludes open orders; `"0"` for an account without an unexpired option. |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_value` | `string` | Yes |  |
| `vault_deposit_holds` | array<[`VaultDepositHold`](#vaultdeposithold)> | Yes |  |

### `SubaccountValueEntry`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `currency` | `string` | Yes | The manager's currencies, comma-joined; empty if it has none listed. |
| `initial_margin` | `string` (decimal) | Yes | Initial margin at the sample, positive meaning healthy. |
| `maintenance_margin` | `string` (decimal) | Yes | Maintenance margin at the sample, positive meaning healthy. |
| `margin_type` | `string` | Yes | Manager's margin model — "SM" or "PM2". |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `subaccount_value` | `string` (decimal) | Yes | Mark-to-market value, e12 fixed point on the wire as a decimal string. |
| `timestamp` | `integer` (int64) | Yes | The instant this sample is as-of, unix milliseconds. |

### `SubaccountValueHistoryResult`

By-wallet lookups return every owned subaccount's samples, concatenated and tagged with `subaccount_id` — not a summed wallet total. Coverage is ragged by design: a subaccount contributes no entry for buckets in which it held nothing, rather than reporting a zero it never had. Callers plotting a wallet total must group by `subaccount_id` and carry each series forward.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `subaccount_value_history` | array<[`SubaccountValueEntry`](#subaccountvalueentry)> | Yes |  |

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

### `TradeHistoryResponse`

A trade as returned by `private/get_trade_history`. Mirrors a private trades subscription event, except `batch_status` is the settlement status (`null` until the batch settles).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `batch_status` | [`BatchStatus`](#batchstatus) \| `null` | No |  |
| `block_trade_id` | `string` (uuid) \| `null` | Yes | Optional UUID v4 string |
| `direction` | [`Direction`](#direction) | Yes |  |
| `expected_rebate` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `extra_fee` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `index_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `instrument_name` | `string` | Yes |  |
| `is_transfer` | `boolean` | Yes |  |
| `label` | `string` | Yes |  |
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

### `TradingviewCandle`

Single trades OHLCV candle in `public/get_tradingview_chart_data`. `timestamp` and `timestamp_bucket` are the bucket start in UTC seconds.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `close_price` | `string` | Yes |  |
| `high_price` | `string` | Yes |  |
| `low_price` | `string` | Yes |  |
| `open_price` | `string` | Yes |  |
| `timestamp` | `integer` (int64) | Yes |  |
| `timestamp_bucket` | `integer` (int64) | Yes |  |
| `volume_contracts` | `string` | Yes |  |
| `volume_usd` | `string` | Yes |  |

### `TransferActionDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `asset` | `string` | Yes |  |
| `max_fee_usd` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `new_subaccount_manager` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `sub_id` | `string` | Yes |  |
| `to_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `TransferEntry`

`amount` and `fee` are decimal strings (e.g. `"1.1"`). `is_outgoing` marks the caller's side; on the sender's row `amount` is the gross debited and `fee` the in-kind fee, on the receiver's row `amount` is the net credited and `fee` is 0. `operation_id`/`batch_uuid` are stable uuids.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `asset` | `string` | Yes |  |
| `batch_status` | [`BatchStatus`](#batchstatus) | Yes |  |
| `batch_uuid` | `string` | Yes |  |
| `fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `from_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `from_wallet` | `string` | Yes |  |
| `is_outgoing` | `boolean` | Yes |  |
| `operation_id` | `string` | Yes |  |
| `timestamp` | `integer` (uint64) | Yes | Unix milliseconds.<br>_min: `0.0`_ |
| `to_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `to_wallet` | `string` | Yes |  |
| `tx_hash` | `string` \| `null` | No |  |

### `TransferHistoryResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `transfers` | array<[`TransferEntry`](#transferentry)> | Yes |  |

### `TransferPositionsDebugResponse`

`private/transfer_positions_debug` result: the maker and taker actions the route rebuilds, exactly as `private/transfer_positions` verifies them.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `maker_result` | [`TransferPositionsMakerDebugResponse`](#transferpositionsmakerdebugresponse) | Yes |  |
| `taker_result` | [`TransferPositionsTakerDebugResponse`](#transferpositionstakerdebugresponse) | Yes |  |

### `TransferPositionsMakerActionInputData`

The `Action` envelope a debug route rebuilt from the request inputs, plus its decoded action data — i.e. what the signature commits to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | [`RfqMakerActionDataResponse`](#rfqmakeractiondataresponse) | Yes |  |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `module` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `owner` | `string` | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `TransferPositionsMakerDebugResponse`

Debug-route payload for one rebuilt action: the EIP-712 hashes plus the action input fields.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes | EIP-712 struct hash of the `Action`: `keccak256(abi.encode(action_typehash, …, encoded_data_hashed, …))`. |
| `action_typehash` | `string` | Yes | `ACTION_TYPEHASH` — keccak of the `Action` struct type string; invariant across deployments. |
| `domain_separator` | `string` | Yes | EIP-712 domain separator of the Matching contract for this deployment. |
| `encoded_data` | `string` | Yes | ABI-encoded, module-specific action payload (the `data` bytes), 0x-hex. |
| `encoded_data_hashed` | `string` | Yes | `keccak256(encoded_data)` — the value packed into the struct hash. |
| `expected_signer` | `string` | Yes | The signer the signature is checked against. |
| `input_data` | [`TransferPositionsMakerActionInputData`](#transferpositionsmakeractioninputdata) | Yes | The rebuilt `Action` envelope and its decoded module-specific `data`. |
| `module` | `string` | Yes | Per-action module contract address bound into the signed struct. |
| `owner` | `string` | Yes | Wallet that owns the subaccount the action applies to. |
| `recovered_signer` | `string` \| `null` | No | null on the debug routes (no signature is checked there); on a signature-mismatch error this is the address actually recovered. |
| `typed_data_hash` | `string` | Yes | Final EIP-712 digest the client signs: `keccak256(0x1901 \|\| domain_separator \|\| action_hash)`. |

### `TransferPositionsRequest`

Params for `private/transfer_positions`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `maker_params` | [`SignedTransferQuoteRequest`](#signedtransferquoterequest) | Yes |  |
| `taker_params` | [`SignedTransferQuoteRequest`](#signedtransferquoterequest) | Yes |  |
| `wallet` | [`Address`](#address) | Yes |  |

### `TransferPositionsResponse`

Result for `private/transfer_positions`. Carries the synthesized maker and taker quote payloads so clients see a response shape parallel to `private/execute_quote`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `maker_quote` | [`Quote`](#quote) | Yes |  |
| `taker_quote` | [`Quote`](#quote) | Yes |  |

### `TransferPositionsTakerActionInputData`

The `Action` envelope a debug route rebuilt from the request inputs, plus its decoded action data — i.e. what the signature commits to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | [`RfqTakerActionDataResponse`](#rfqtakeractiondataresponse) | Yes |  |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `module` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `owner` | `string` | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `TransferPositionsTakerDebugResponse`

Debug-route payload for one rebuilt action: the EIP-712 hashes plus the action input fields.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes | EIP-712 struct hash of the `Action`: `keccak256(abi.encode(action_typehash, …, encoded_data_hashed, …))`. |
| `action_typehash` | `string` | Yes | `ACTION_TYPEHASH` — keccak of the `Action` struct type string; invariant across deployments. |
| `domain_separator` | `string` | Yes | EIP-712 domain separator of the Matching contract for this deployment. |
| `encoded_data` | `string` | Yes | ABI-encoded, module-specific action payload (the `data` bytes), 0x-hex. |
| `encoded_data_hashed` | `string` | Yes | `keccak256(encoded_data)` — the value packed into the struct hash. |
| `expected_signer` | `string` | Yes | The signer the signature is checked against. |
| `input_data` | [`TransferPositionsTakerActionInputData`](#transferpositionstakeractioninputdata) | Yes | The rebuilt `Action` envelope and its decoded module-specific `data`. |
| `module` | `string` | Yes | Per-action module contract address bound into the signed struct. |
| `owner` | `string` | Yes | Wallet that owns the subaccount the action applies to. |
| `recovered_signer` | `string` \| `null` | No | null on the debug routes (no signature is checked there); on a signature-mismatch error this is the address actually recovered. |
| `typed_data_hash` | `string` | Yes | Final EIP-712 digest the client signs: `keccak256(0x1901 \|\| domain_separator \|\| action_hash)`. |

### `TransferSpotActionInputData`

The `Action` envelope a debug route rebuilt from the request inputs, plus its decoded action data — i.e. what the signature commits to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | [`TransferActionDataResponse`](#transferactiondataresponse) | Yes |  |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `module` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `owner` | `string` | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `TransferSpotDebugResponse`

Debug-route payload for one rebuilt action: the EIP-712 hashes plus the action input fields.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes | EIP-712 struct hash of the `Action`: `keccak256(abi.encode(action_typehash, …, encoded_data_hashed, …))`. |
| `action_typehash` | `string` | Yes | `ACTION_TYPEHASH` — keccak of the `Action` struct type string; invariant across deployments. |
| `domain_separator` | `string` | Yes | EIP-712 domain separator of the Matching contract for this deployment. |
| `encoded_data` | `string` | Yes | ABI-encoded, module-specific action payload (the `data` bytes), 0x-hex. |
| `encoded_data_hashed` | `string` | Yes | `keccak256(encoded_data)` — the value packed into the struct hash. |
| `expected_signer` | `string` | Yes | The signer the signature is checked against. |
| `input_data` | [`TransferSpotActionInputData`](#transferspotactioninputdata) | Yes | The rebuilt `Action` envelope and its decoded module-specific `data`. |
| `module` | `string` | Yes | Per-action module contract address bound into the signed struct. |
| `owner` | `string` | Yes | Wallet that owns the subaccount the action applies to. |
| `recovered_signer` | `string` \| `null` | No | null on the debug routes (no signature is checked there); on a signature-mismatch error this is the address actually recovered. |
| `typed_data_hash` | `string` | Yes | Final EIP-712 digest the client signs: `keccak256(0x1901 \|\| domain_separator \|\| action_hash)`. |

### `TransferSpotExternalActionInputData`

The `Action` envelope a debug route rebuilt from the request inputs, plus its decoded action data — i.e. what the signature commits to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | [`ExternalTransferActionDataResponse`](#externaltransferactiondataresponse) | Yes |  |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `module` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `owner` | `string` | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `TransferSpotExternalDebugResponse`

Debug-route payload for one rebuilt action: the EIP-712 hashes plus the action input fields.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes | EIP-712 struct hash of the `Action`: `keccak256(abi.encode(action_typehash, …, encoded_data_hashed, …))`. |
| `action_typehash` | `string` | Yes | `ACTION_TYPEHASH` — keccak of the `Action` struct type string; invariant across deployments. |
| `domain_separator` | `string` | Yes | EIP-712 domain separator of the Matching contract for this deployment. |
| `encoded_data` | `string` | Yes | ABI-encoded, module-specific action payload (the `data` bytes), 0x-hex. |
| `encoded_data_hashed` | `string` | Yes | `keccak256(encoded_data)` — the value packed into the struct hash. |
| `expected_signer` | `string` | Yes | The signer the signature is checked against. |
| `input_data` | [`TransferSpotExternalActionInputData`](#transferspotexternalactioninputdata) | Yes | The rebuilt `Action` envelope and its decoded module-specific `data`. |
| `module` | `string` | Yes | Per-action module contract address bound into the signed struct. |
| `owner` | `string` | Yes | Wallet that owns the subaccount the action applies to. |
| `recovered_signer` | `string` \| `null` | No | null on the debug routes (no signature is checked there); on a signature-mismatch error this is the address actually recovered. |
| `typed_data_hash` | `string` | Yes | Final EIP-712 digest the client signs: `keccak256(0x1901 \|\| domain_separator \|\| action_hash)`. |

### `TriggerPriceType`

- **Type:** `string` (enum)
- **Allowed values:** `"mark"`, `"index"`

### `TriggerType`

- **Type:** `string` (enum)
- **Allowed values:** `"stoploss"`, `"takeprofit"`

### `UniverseManagers`

The managers risk-pricing a currency within one universe.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pm` | `integer` (uint32) \| `null` | No | PMRM2 manager id risking this currency in the universe.<br>_min: `0.0`_ |
| `risk_universe_id` | `integer` (uint32) | Yes | _min: `0.0`_ |
| `risk_universe_name` | `string` \| `null` | No | Display name of the universe (uppercase, e.g. "PRIME"); absent until set by the exchange. |
| `sm` | `integer` (uint32) \| `null` | No | SRM manager id risking this currency in the universe.<br>_min: `0.0`_ |

### `UpdateVaultInfoRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `description` | `string` \| `null` | No | _default: `null`_ |
| `mtm_cap` | `string` (decimal) \| `null` | No | Advisory mark-to-market cap in USD, as a decimal string (e.g. `"1000"`). Send `null` to remove the cap; omit the field to leave it unchanged.<br>_default: `null`_ |
| `name` | `string` \| `null` | No | _default: `null`_ |
| `subaccount_id` | `integer` (uint64) | Yes | The vault's subaccount ID; the caller must be the vault's curator.<br>_min: `0.0`_ |
| `whitelist_only` | `boolean` \| `null` | No | _default: `null`_ |

### `UpdateWhitelistedRecipientsActionDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `add` | array<`string`> | Yes |  |
| `remove` | array<`string`> | Yes |  |

### `UpdateWhitelistedRecipientsActionInputData`

The `Action` envelope a debug route rebuilt from the request inputs, plus its decoded action data — i.e. what the signature commits to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `data` | [`UpdateWhitelistedRecipientsActionDataResponse`](#updatewhitelistedrecipientsactiondataresponse) | Yes |  |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `module` | `string` | Yes |  |
| `nonce` | `string` | Yes |  |
| `owner` | `string` | Yes |  |
| `signer` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `UpdateWhitelistedRecipientsDebugResponse`

Debug-route payload for one rebuilt action: the EIP-712 hashes plus the action input fields.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `action_hash` | `string` | Yes | EIP-712 struct hash of the `Action`: `keccak256(abi.encode(action_typehash, …, encoded_data_hashed, …))`. |
| `action_typehash` | `string` | Yes | `ACTION_TYPEHASH` — keccak of the `Action` struct type string; invariant across deployments. |
| `domain_separator` | `string` | Yes | EIP-712 domain separator of the Matching contract for this deployment. |
| `encoded_data` | `string` | Yes | ABI-encoded, module-specific action payload (the `data` bytes), 0x-hex. |
| `encoded_data_hashed` | `string` | Yes | `keccak256(encoded_data)` — the value packed into the struct hash. |
| `expected_signer` | `string` | Yes | The signer the signature is checked against. |
| `input_data` | [`UpdateWhitelistedRecipientsActionInputData`](#updatewhitelistedrecipientsactioninputdata) | Yes | The rebuilt `Action` envelope and its decoded module-specific `data`. |
| `module` | `string` | Yes | Per-action module contract address bound into the signed struct. |
| `owner` | `string` | Yes | Wallet that owns the subaccount the action applies to. |
| `recovered_signer` | `string` \| `null` | No | null on the debug routes (no signature is checked there); on a signature-mismatch error this is the address actually recovered. |
| `typed_data_hash` | `string` | Yes | Final EIP-712 digest the client signs: `keccak256(0x1901 \|\| domain_separator \|\| action_hash)`. |

### `UpdateWhitelistedRecipientsRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `add` | array<`string`> | Yes | Recipient wallet addresses to add to the whitelist. |
| `nonce` | `string` | Yes |  |
| `remove` | array<`string`> | Yes | Recipient wallet addresses to remove from the whitelist. |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signer` | `string` | Yes |  |
| `wallet` | `string` | Yes | Wallet whose whitelist is being updated; becomes the action owner. |

### `UpdateWhitelistedRecipientsResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `whitelisted_recipients` | array<`string`> | Yes | The account's whitelisted recipients after the update was applied. |

### `Vault`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `benchmark_price` | `string` (decimal) \| `null` | No | USD spot price of the HWM benchmark asset (`1.0` for feed-less USD vaults). null when a configured benchmark has no resolvable price.<br>_default: `null`_ |
| `curator` | [`Address`](#address) | Yes | The vault's curator — the owner wallet of the vault subaccount. |
| `curator_shares` | `string` (decimal) | Yes | Shares held by the curator (the vault subaccount's owner) — their skin-in-the-game. Same units as `protocol.total_shares`. |
| `description` | `string` | Yes |  |
| `mtm_cap` | `string` (decimal) \| `null` | No | Optional non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted<br>_default: `null`_ |
| `name` | `string` | Yes |  |
| `nav_benchmark` | `string` (decimal) \| `null` | No | Live NAV expressed in the HWM benchmark asset's units. null when the vault couldn't be priced or its configured benchmark has no spot price.<br>_default: `null`_ |
| `nav_usd` | `string` (decimal) \| `null` | No | Live mark-to-market NAV (USD) — signed, so an insolvent vault surfaces as a negative value. null only when the vault couldn't be priced (e.g. missing data). Divide by `protocol.total_shares` for the pre-fee share price.<br>_default: `null`_ |
| `protocol` | [`ProtocolVault`](#protocolvault) | Yes |  |
| `simulated_share_price_usd` | `string` (decimal) \| `null` | No | Live share price (USD/share) as if curator fees were settled now — the price a depositor/withdrawer faces. null when unpriceable or the vault is insolvent (a fee settlement on negative NAV is meaningless).<br>_default: `null`_ |
| `whitelist_only` | `boolean` | Yes |  |

### `VaultActionResponse`

A vault action as surfaced to the requesting user. Monetary fields (amounts, prices, share price) are decimal strings.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `after_shares` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `before_shares` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `creation_timestamp_ms` | `integer` (int64) | Yes | Timestamp the request was created (ms). |
| `entry_price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `error_reason` | `string` | Yes |  |
| `event_ts` | `integer` (int64) | Yes | Timestamp of this event (ms). |
| `event_type` | `string` | Yes | "vault_deposit" \| "vault_withdraw" \| "vault_force_withdraw" \| "vault_cancel". |
| `exit_price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `operation_uuid` | `string` | Yes |  |
| `share_price` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `shares_delta` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `shares_requested` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `status` | `string` | Yes | While the action is in the queue, can be one of the following: "enqueued" \| "sequencer_applied" \| "user_cancel" \| "curator_reject" \| "protocol_reject" \| "expired".<br>Once action is applied in the protocol, the status takes on `BatchStatus` values: "Batching" \| "Executing" \| "Da" \| "Proving" \| "Settling" \| "Settled" or an error. |
| `user_action_hash` | `string` | Yes |  |
| `vault_nonce` | `string` | Yes |  |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `wallet` | `string` | Yes |  |

### `VaultCancelResponse`

Returned by `cancel_all_vault_requests`: identifiers to track the on-chain `VaultCancel` operation plus the ids of the wallet's pending requests that were cancelled.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `cancelled_request_ids` | array<[`VaultRequestId`](#vaultrequestid)> | Yes |  |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `VaultConfig`

Configuration for a vault subaccount's deposit/withdrawal controls.

Every field is immutable after vault creation. Mutable, informational settings (descriptions, an advisory TVL cap) live in off-chain vault state, not here.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `benchmark_asset` | [`Address`](#address) \| `null` | No | Spot asset the high-water mark is denominated in. null is the feed-less default: the HWM is a constant USD unit (reads no feed, so a deposit-asset depeg cannot manufacture a performance fee). An address denominates the HWM in that spot asset's units — performance fees then accrue only on outperformance measured in the benchmark (e.g. an ETH vault charging fees on ETH-outperformance, not on an ETH-price rally). |
| `cooldown_sec` | `integer` (uint64) | Yes | Min seconds between a holder's last deposit and their withdrawal.<br>_min: `0.0`_ |
| `deposit_spot_asset` | [`Address`](#address) | Yes |  |
| `management_fee_bps` | `integer` (uint16) | Yes | _min: `0.0`_ |
| `max_slippage_bps` | `integer` (uint16) | Yes | Max deviation of the curator's quoted share price from the mtm-derived price, both sides. Bounded at creation by the protocol-wide maximum slippage limit.<br>_min: `0.0`_ |
| `performance_fee_bps` | `integer` (uint16) | Yes | _min: `0.0`_ |

### `VaultCreateResponse`

Returned by `create_vault`: identifiers to track the on-chain `CreateVault` operation.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `VaultDepositHold`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` | Yes |  |
| `asset_name` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `vault_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `VaultForceBurnResponse`

Returned by `force_burn`: identifiers to track the on-chain `ForceBurn` operation.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `VaultIdsResponse`

Returned by `get_curated_vaults` / `get_shareholder_vaults`: the vault subaccount ids the caller curates / holds shares in.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `subaccount_ids` | array<`integer` (uint64)> | Yes |  |

### `VaultPerformanceHistoryResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `points` | array<[`VaultPerformancePointResponse`](#vaultperformancepointresponse)> | Yes |  |
| `resolution` | [`PerformanceResolution`](#performanceresolution) | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `VaultPerformancePointResponse`

One point in a vault's performance series. `ts` is the bucket time (epoch millis); each monetary value is the bucket's last sample as a decimal string. Live prices are nullable (a vault that couldn't be priced).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `benchmark_price` | `string` (decimal) \| `null` | Yes | Optional non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `curator_shares` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `global_hwm` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `nav` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `nav_benchmark` | `string` (decimal) \| `null` | Yes | Optional decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits, or null; a string or JSON number is accepted |
| `share_price` | `string` (decimal) | Yes | Decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `total_shares` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `ts` | `integer` (int64) | Yes |  |

### `VaultRequestAckResponse`

Returned by `request_vault_deposit` / `request_vault_withdraw`: the id the queued request was assigned (the user's handle for polling / cancelling).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `request_id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |

### `VaultRequestId`

Composite vault request id: `(vault_subaccount_id, wallet, vault_nonce)`

Useful as a stable dedup key across off-chain and on-chain vault events.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `vault_nonce` | `string` | Yes |  |
| `vault_subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `wallet` | [`Address`](#address) | Yes |  |

### `VaultRequestResponse`

One queued deposit/withdraw request as surfaced to the curator.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `creation_timestamp_ms` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `id` | [`VaultRequestId`](#vaultrequestid) | Yes |  |
| `signed_action` | [`SignedAction`](#signedaction) | Yes | The user's signed deposit/withdraw envelope; the curator pairs their `MintShares`/`BurnShares` approval against it. |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `user_action_hash` | `string` | Yes | 0x-prefixed hex of the 32-byte user-action hash the curator commits to. |
| `wallet` | [`Address`](#address) | Yes |  |

### `VaultSettleResponse`

Returned by `mint_vault_shares` / `burn_vault_shares`: identifiers to track the on-chain `MintShares` / `BurnShares` settlement.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `op_uuid` | `string` | Yes |  |
| `operation_id` | `integer` (uint64) | Yes | _min: `0.0`_ |

### `VaultShareEntryResponse`

One row of `get_vault_shares`: the caller's share balance in a vault plus the full enriched vault row (same shape as `public/get_vault`).

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `shares` | `string` (decimal) | Yes | Shares the caller holds. Same units as `vault.protocol.total_shares`. |
| `vault` | [`Vault`](#vault) | Yes |  |

### `VaultSharesResponse`

Returned by `get_vault_shares`: one entry per vault the wallet holds shares in.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `vaults` | array<[`VaultShareEntryResponse`](#vaultshareentryresponse)> | Yes |  |

### `VaultsResponse`

Returned by `public/get_vaults`: one page of vaults plus pagination info. Each row carries its subaccount id under `protocol.subaccount_id`.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `pagination` | [`Pagination`](#pagination) | Yes |  |
| `vaults` | array<[`Vault`](#vault)> | Yes |  |

### `VerifyBlockTradeRequest`

A signed side, as `private/execute_block_trade` takes it, and its role.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `client` | `string` | No | _default: `""`_ |
| `direction` | [`Direction`](#direction) | Yes |  |
| `extra_fee` | `string` (decimal) | No | Broker fee for this side, in USD, paid to the owner of `referral_code`. It is not signed. The side's `max_fee` caps the total fee.<br>_default: `"0"`_ |
| `label` | `string` | No | _default: `""`_ |
| `legs` | array<[`PricedLegParamsAndResponse`](#pricedlegparamsandresponse)> | Yes |  |
| `max_fee` | `string` (decimal) | Yes | Highest total fee this side pays, in USD, including `extra_fee`. |
| `nonce` | `string` | Yes |  |
| `referral_code` | `string` | No | _default: `""`_ |
| `role` | [`LiquidityRole`](#liquidityrole) | Yes | The payload this side signed: `maker` (a quote) or `taker` (an execution). |
| `signature` | `string` | Yes |  |
| `signature_expiry_sec` | `integer` (int64) | Yes |  |
| `signer` | [`Address`](#address) | Yes |  |
| `subaccount_id` | `integer` (int64) | Yes |  |

### `VolFeedDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `confidence` | `string` | Yes |  |
| `currency` | `string` | Yes |  |
| `deadline` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `expiry` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `signatures` | [`OracleSignatureDataResponse`](#oraclesignaturedataresponse) | Yes |  |
| `timestamp` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `vol_data` | [`VolSVIParamDataResponse`](#volsviparamdataresponse) | Yes |  |

### `VolSVIParamDataResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `SVI_a` | `string` | Yes |  |
| `SVI_b` | `string` | Yes |  |
| `SVI_fwd` | `string` | Yes |  |
| `SVI_m` | `string` | Yes |  |
| `SVI_refTau` | `string` | Yes |  |
| `SVI_rho` | `string` | Yes |  |
| `SVI_sigma` | `string` | Yes |  |

### `WithdrawAddressEntry`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `address_kind` | [`AddressKind`](#addresskind) | Yes |  |
| `chain_id` | `integer` (uint64) | Yes | Destination chain. Solana is 101 (devnet 103).<br>_min: `0.0`_ |
| `recipient` | `string` | Yes | `0x` bytes32 the factory forwards to. |
| `recipient_display` | `string` | Yes | The recipient as registered: checksummed on EVM, base58 on Solana. |
| `whitelisted` | `boolean` | Yes | On the account's `whitelisted_recipients`, so session keys may withdraw to it. |
| `withdraw_address` | `string` | Yes |  |

### `WithdrawalEntry`

`amount` and `fee` are decimal strings (e.g. `"1.1"`); the net sent to the recipient is `amount - fee`. `wallet` is the account owner; `recipient` is the L1 destination. `asset` is the currency name (e.g. `"USDC"`); `erc20_address` is the on-chain ERC20 the funds settle against (WETH for native ETH). `operation_id`/`batch_uuid` are the stable uuids.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `asset` | `string` | Yes |  |
| `batch_status` | [`BatchStatus`](#batchstatus) | Yes |  |
| `batch_uuid` | `string` | Yes |  |
| `erc20_address` | `string` | Yes |  |
| `fee` | `string` (decimal) | Yes | Non-negative decimal string of the human value (e.g. `"1.5"`), up to 12 fractional digits; a string or JSON number is accepted |
| `forward` | [`WithdrawalForward`](#withdrawalforward) \| `null` | No | Present when `recipient` is a withdraw address: the forward to its home chain. |
| `operation_id` | `string` | Yes |  |
| `recipient` | `string` | Yes |  |
| `subaccount_id` | `integer` (uint64) | Yes | _min: `0.0`_ |
| `timestamp` | `integer` (uint64) | Yes | Unix milliseconds.<br>_min: `0.0`_ |
| `tx_hash` | `string` \| `null` | No |  |
| `wallet` | `string` | Yes |  |

### `WithdrawalForward`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `amount_forwarded` | `string` (decimal) \| `null` | Yes | This withdrawal's share of what sent forwards carried. OFT dust stays at the withdraw address for the next forward, so slightly less may arrive. |
| `chain_id` | `integer` (uint64) | Yes | The destination chain. Solana is 101 (devnet 103).<br>_min: `0.0`_ |
| `destination_tx` | `string` \| `null` | No |  |
| `forward_tx` | `string` \| `null` | No | The latest Ethereum `processWithdrawal` (or owner `recover`) tx that carried it. |
| `hold_reason` | `string` \| `null` | No | `no_route`, `route_unavailable` or `dust`; set only when `held`. |
| `message_id` | `string` \| `null` | No | LayerZero guid or CCIP message id. |
| `rail` | `string` \| `null` | No | `layerzero` or `ccip`; none before a forward is sent and for a recovery. |
| `recipient` | `string` | Yes | Who it forwards to: base58 on Solana, checksummed on EVM. |
| `status` | [`WithdrawalForwardStatus`](#withdrawalforwardstatus) | Yes |  |

### `WithdrawalForwardStatus`

Where a forward is, in lifecycle order. A withdrawal paid in parts shows its least advanced part.

**oneOf** of:

- `string` enum(`"delivered"`)
- `string` enum(`"awaiting_payout"`) — The outbox has not paid all of it yet: batching, queued or throttled.
- `string` enum(`"pending"`) — Paid to the withdraw address; the forward is not sent yet.
- `string` enum(`"held"`) — Not forwarding; see `hold_reason`. Show `route_unavailable` as delayed.
- `string` enum(`"in_flight"`) — Bridge message sent, not yet delivered.
- `string` enum(`"failed"`) — The bridge reported a failure. An ops retry can still deliver it.
- `string` enum(`"recovered"`) — Pulled back by the owner for a manual refund.

### `WithdrawalHistoryResult`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `withdrawals` | array<[`WithdrawalEntry`](#withdrawalentry)> | Yes |  |
