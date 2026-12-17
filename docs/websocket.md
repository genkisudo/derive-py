# Derive v3 API — WebSocket Methods Reference

> **Version:** `0.2.0`  
> **AsyncAPI:** `3.0.0`  
> **Source:** https://docs.derive.xyz/websocket.asyncapi.json

Generated AsyncAPI 3.0 spec for the Derive v3 WebSocket + HTTP POST API.

## Servers

| Name | Protocol | Host |
| --- | --- | --- |
| `production` | `wss` | `api.derive.xyz` |
| `testnet` | `wss` | `testnet.api.derive.xyz` |

## Table of Contents

- [Channels](#channels) (4 channels)
  - [Authenticate a WebSocket connection (`publicLogin`)](#authenticate-a-websocket-connection-publiclogin)
  - [Subscribe to notification channels (`subscribe`)](#subscribe-to-notification-channels-subscribe)
  - [Unsubscribe from notification channels (`unsubscribe`)](#unsubscribe-from-notification-channels-unsubscribe)
  - [Enable or disable cancel on disconnect (`privateSetCancelOnDisconnect`)](#enable-or-disable-cancel-on-disconnect-privatesetcancelondisconnect)
- [Schemas](#schemas) (9 schemas)

## Channels

### Authenticate a WebSocket connection (`publicLogin`)

**Address:** `/v3/ws` | **Tags:** `Methods`

WebSocket-only method that authenticates the connection so subsequent private/* calls and private channel subscriptions act on your wallet without per-request headers. Pass the wallet address, a millisecond UTC timestamp, and an EIP-191 signature of that timestamp made by either the wallet itself or one of its registered session keys. Returns the subaccount ids the authenticated key can access.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `send_publicLogin` | `receive` | `publicLoginRequest` |
| `receive_publicLogin` | `send` | `publicLoginResponse` |

#### Messages

##### `publicLoginRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"public/login"` | Yes |  |
| `params` | [`LoginRequest`](#loginrequest) | Yes |  |

##### `publicLoginResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |

**anyOf** of:

- **Variant 1**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `result` | array<`integer` (uint64)> | Yes |  |

- **Variant 2**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `error` | [`RPCError`](#rpcerror) | Yes |  |


### Subscribe to notification channels (`subscribe`)

**Address:** `/v3/ws` | **Tags:** `Methods`

WebSocket-only method that subscribes the connection to one or more notification channels by name — see the Subscriptions section for the available channels and their address formats (e.g. orderbook.ETH-PERP.10.20). Duplicate names are deduplicated; private channels require a logged-in connection with access to the referenced subaccount. Returns a per-channel status map ("ok" or an error string) plus the connection's full set of subscriptions after the call.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `send_subscribe` | `receive` | `subscribeRequest` |
| `receive_subscribe` | `send` | `subscribeResponse` |

#### Messages

##### `subscribeRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"subscribe"` | Yes |  |
| `params` | [`SubscribeParams`](#subscribeparams) | Yes |  |

##### `subscribeResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |

**anyOf** of:

- **Variant 1**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `result` | [`SubscribeResult`](#subscriberesult) | Yes |  |

- **Variant 2**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `error` | [`RPCError`](#rpcerror) | Yes |  |


### Unsubscribe from notification channels (`unsubscribe`)

**Address:** `/v3/ws` | **Tags:** `Methods`

WebSocket-only method that removes the connection's subscriptions for the given channel names; omit channels (or pass null) to unsubscribe from everything. Returns a per-channel status map ("ok" or an error string) plus the subscriptions that remain after the call.

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `send_unsubscribe` | `receive` | `unsubscribeRequest` |
| `receive_unsubscribe` | `send` | `unsubscribeResponse` |

#### Messages

##### `unsubscribeRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"unsubscribe"` | Yes |  |
| `params` | [`UnsubscribeParams`](#unsubscribeparams) | Yes |  |

##### `unsubscribeResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |

**anyOf** of:

- **Variant 1**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `result` | [`UnsubscribeResult`](#unsubscriberesult) | Yes |  |

- **Variant 2**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `error` | [`RPCError`](#rpcerror) | Yes |  |


### Enable or disable cancel on disconnect (`privateSetCancelOnDisconnect`)

**Address:** `/v3/ws` | **Tags:** `Methods`

WebSocket-only method that toggles cancel on disconnect for the authenticated wallet. While enabled, dropping the WebSocket connection cancels the orders placed with mmp true and the quotes sent on that connection. Orders without mmp true, trigger orders, and algo orders are not cancelled. Pass wallet and enabled true or false; omitting enabled leaves the setting unchanged. Requires a session key with full trade scope over all subaccounts; returns "ok".

#### Operations

| Operation | Action | Messages |
| --- | --- | --- |
| `send_privateSetCancelOnDisconnect` | `receive` | `privateSetCancelOnDisconnectRequest` |
| `receive_privateSetCancelOnDisconnect` | `send` | `privateSetCancelOnDisconnectResponse` |

#### Messages

##### `privateSetCancelOnDisconnectRequest`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `headers` | map<`string`, `any`> \| `null` | No | Non-standard; used by `auth/login`. |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |
| `method` | `"private/set_cancel_on_disconnect"` | Yes |  |
| `params` | [`SetCancelOnDisconnectRequest`](#setcancelondisconnectrequest) | Yes |  |

##### `privateSetCancelOnDisconnectResponse`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `id` | [`JsonRpcId`](#jsonrpcid) | Yes |  |

**anyOf** of:

- **Variant 1**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `result` | [`SetCancelOnDisconnectResponse`](#setcancelondisconnectresponse) | Yes |  |

- **Variant 2**

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `error` | [`RPCError`](#rpcerror) | Yes |  |


## Schemas

### `JsonRpcId`

**anyOf** of:

- `string`
- `number`
- `null`

### `LoginRequest`

Login params. The wallet/timestamp/signature fields are typically supplied via headers (`X-Derive*`) for REST and via the JSON body for websocket; all are optional on the wire and validated server-side.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `signature` | `string` \| `null` | No | EIP-191 signature of the `timestamp` string, signed by the wallet or session key.<br>_default: `null`_ |
| `timestamp` | `integer` (uint64) \| `null` | No | Milliseconds since Unix epoch. Accepted as either a JSON number or a string-encoded integer.<br>_default: `null`, min: `0.0`_ |
| `wallet` | `string` \| `null` | No | Owner of account (not the session key).<br>_default: `null`_ |

### `RPCError`

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `code` | `integer` (int64) | Yes |  |
| `data` | `string` \| `null` | No |  |
| `message` | `string` | Yes |  |

### `SetCancelOnDisconnectRequest`

`private/set_cancel_on_disconnect` params. `wallet` is captured by the auth context.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `enabled` | `boolean` \| `null` | No | Whether to enable or disable cancel on disconnect.<br>_default: `null`_ |
| `wallet` | `string` \| `null` | No | Wallet address.<br>_default: `null`_ |

### `SetCancelOnDisconnectResponse`

The literal string `"ok"` returned on success.

- **Type:** `string` (enum)
- **Allowed values:** `"ok"`

### `SubscribeParams`

Params for `subscribe`. `channels` is the required list of channel names to subscribe to.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `channels` | array<`string`> | Yes |  |

### `SubscribeResult`

Result for `subscribe`. `status` maps each requested channel to `"ok"` or an error string; `current_subscriptions` is the full set of channels the connection is subscribed to after the operation.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `current_subscriptions` | array<`string`> | Yes |  |
| `status` | map<`string`, `any`> | Yes |  |

### `UnsubscribeParams`

Params for `unsubscribe`. `channels` is optional.

When omitted (or null) the connection unsubscribes from all channels.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `channels` | array<`string`> \| `null` | No | _default: `null`_ |

### `UnsubscribeResult`

Result for `unsubscribe`. `status` maps each requested channel to `"ok"` or an error string; `remaining_subscriptions` is the set of channels the connection is still subscribed to after the operation.

| Field | Type | Required | Description |
| --- | --- | :---: | --- |
| `remaining_subscriptions` | array<`string`> | Yes |  |
| `status` | map<`string`, `any`> | Yes |  |
