# Protected fields, approvals and message replies

Host-owned interactions for protocol 0.3.0. Each needs
`automatic_retry = false` and, in an installed package, a grant per kind. Wormation
0.61+ also runs them from a development link without grants; older hosts reject the
link. A rebuild stops runs that wait for an answer. A linked protected action still
needs a target under **Protected HTTP bindings** below the linked directory.

## Send or receive a protected field

Requires Wormation 0.53 or later. Use this when a node must send a stored secret in a request body or receive a
newly issued token. Without a matching reviewed profile, stop and request one.

For a supported protected profile use the SDK `fixtures/v3/protected.*`
example. Declare `protectedHttp` on an isolated 0.3.0 HTTP kind
with `requiredHttpCredential: true`, `fields: []`, static main ports and no
batch or automatic retry. Build the public request from the supplied target
only. For `updateRepoSecret`, PUT `{}` with no headers; the worker injects
`data`. Capture returns only `id` and `captured`. Never add a raw response
or ordinary fetch fallback. Request a reviewed host profile for other routes.

On Wormation 0.53+, use a `protectedHttp` array for scoped Forgejo actions
with matching effects, output and credential types. Use the host-supplied
`action`. A `protected-read` guest receives a completion marker; the worker
emits the approved records. For `protected-forgejo-sign` send the reviewed
method and URL without headers or a body. The worker constructs the activity
and signs it. Never handle an actor's key or signature in guest code.

| Profile | Extra requirement |
|---|---|
| `updateRepoSecret` | `protected-input` |
| `userCreateToken`, `registerRepoRunner` | `protected-capture` |
| `verifyToken`, `declareRepoRunner` | `protected-consume` |

Put each action group in its own kind. The administrator binds one action and
target; the host adds the `credential`, `binding` and `confirm` selectors. Test
empty results, and that outputs never contain token fragments. Install and verify
the exact package digest you tested. Capture accepts one item. An uncertain write needs an administrator to reconcile
the binding before another attempt.

## Ask for an approval

Use an isolated kind with `requires = ["approval"]`, optionally with `clock` and
`expressions`. Bind exactly one required credential of this form:

```toml
auth = { kind = "approval", value = "key", path = "/api/v10/channels/{channelId}/messages" }
```

Declare fixed `channelId` and `approvalNodeId` fields. Call `notify-approval`
once with a message containing `{"$approval":"approve"}` and
`{"$approval":"reject"}` as the two button IDs. The host replaces them, owns the
callbacks and returns only the HTTP status. A notification never decides a run.

## Wait for a Discord reply

Since Wormation 0.34. Set `signedResponse: true` and use:

```toml
[execution."acme.ask"]
automatic_retry = false
requires = ["expressions", "http", "signed-response"]
```

- Do not declare `batch`. Send exactly one input item per execution.
- Bind one required header credential named `Authorization`, with the fixed
  origin `https://discord.com`. Its value starts with `Bot `.
- The host reads these settings by name: `operation: "wait"`, `channelId`,
  `responderId`, `mode` (`choice` or `text`) and `minutes` (1–10080, default 1440).
  A `resource` field must be `message` or absent.
- POST one message to `https://discord.com/api/v10/channels/<channelId>/messages`
  with one row of buttons. In `choice` mode their `custom_id` values are
  `{"$response":"yes"}` and `{"$response":"no"}`; in `text` mode use one button
  with `{"$response":"open"}`.
- The parsed reply body has either `until` or `item`. Suspend until `until`, or
  emit `item` with `status` `answered` or `timedOut`.
- On resume, make the same call. The host returns the recorded result without
  posting again. If delivery is unknown, check the channel before retrying.

There is no equivalent for other services. Use a Webhook or Approval node there.

[Protected requests](https://docs.wormation.com/wormation/latest/marketplace/plugins.html)
