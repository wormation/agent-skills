# Protected fields and approval links

Protected requests use protocol 0.3.0. Each needs
`automatic_retry = false` and, in an installed package, a grant per kind. Wormation
0.61+ also runs them from a development link without grants; older hosts reject the
link. A linked protected action still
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

Wormation 0.73.0 removes `approval` and `signed-response`. Finish or cancel
pending plugin waits before upgrading. Connect **Discord Approval Link** in
Discord 3.1.0 to **Approval**. Select the bot and channel on the first node.
Set the reviewer, prompt and timeout on the second. Only the authenticated
reviewer can decide in Wormation. Connect the protected action to **approved**.

For another messaging plugin, read execution metadata using `render("$execution", source)`
and append `/approvals?run=` and the URL-encoded run ID to `adminUiUrl`.
Set `WORMATION_PUBLIC_BASE_URL` on the server and every worker, including
development installations. Fail before sending if `adminUiUrl` is null.
Disable automatic retries. Send one link per nonempty batch at offset zero
and forward every input item with its original source. Test at least 16
items and confirm resumption sends no duplicate. Check delivery before
retrying an interrupted run.

[Protected requests](https://docs.wormation.com/wormation/latest/marketplace/plugins.html)
