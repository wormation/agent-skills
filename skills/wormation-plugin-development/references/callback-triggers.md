# Callback triggers

Let a service start a flow through one callback address per application. Requires
protocol 0.3.0 and the Wormation release after 0.60.0. Check host support first.

## Check that it fits

The host answers the callback, filters events and starts the run. **Guest code
never receives or verifies the HTTP request.** The declaration is data.

| Service behavior | Use |
|---|---|
| Unsigned JSON events, one address per app, address check with `hub.challenge` | A callback trigger |
| Signed webhooks | Not available to plugins. Start with a core Webhook node, then use a plugin action |
| Polling | A Schedule node, then a plugin action |
| Streaming | Not available to plugins. Look for a core trigger |

Directory plugins cannot define triggers.

## Declare the kind

- Descriptor: `inputs: []`, `outputs: ["main"]`, no dynamic outputs, category
  `Triggers`, empty `requires`, automatic retry off.
- No credential, no `http`, no other requirement for this kind.

```toml
[execution."acme.activity"]
automatic_retry = false
requires = ["callback-trigger"]
```

Add `callbackTrigger` next to `fields`:

```json
{
  "fields": [
    {"name": "applicationId", "label": "Application ID", "type": "string"},
    {"name": "accountId", "label": "Account ID", "type": "string"},
    {"name": "changes", "label": "Changes", "type": "string", "default": "create,delete"}
  ],
  "callbackTrigger": {
    "challenge": "hub-json",
    "app": {"field": "applicationId", "integer": true},
    "source": "/subscription_id",
    "account": {"event": "/owner_id", "field": "accountId", "integer": true},
    "positive": ["/object_id"],
    "require": [{"event": "/object_type", "in": ["activity"]}],
    "select": [{"event": "/aspect_type", "field": "changes", "in": ["create", "delete"]}],
    "revoke": {"time": "/event_time", "when": [
      {"event": "/object_type", "in": ["athlete"]},
      {"event": "/object_id", "same": "/owner_id"}
    ]},
    "example": {"object_type": "activity", "aspect_type": "create", "object_id": 1,
      "owner_id": 2, "subscription_id": 3, "event_time": 1767225600}
  }
}
```

In JavaScript and Python add the object to the form yourself. In Rust, SDK 0.5.0
builds the same declaration. Call `integer_ids` after `account`:

```rust
use wormation_plugin_sdk::forms::{CallbackTrigger, event_in, event_same, schema};
let form = CallbackTrigger::hub_json("applicationId", "/subscription_id", example)
    .account("/owner_id", "accountId").integer_ids()
    .positive(&["/object_id"])
    .require(vec![event_in("/object_type", vec!["activity"])])
    .select("/aspect_type", "changes", &["create", "delete"])
    .revoke("/event_time", vec![event_in("/object_type", vec!["athlete"]),
        event_same("/object_id", "/owner_id")])
    .add_to(json!({"fields": fields}));
let config_schema = schema(form)?.to_string();
```

| Key | Meaning |
|---|---|
| `app`, `account` | The settings that hold the application and account ID. `integer` accepts positive whole numbers only |
| `source` | Must equal the subscription the administrator configured |
| `positive`, `require` | Conditions an event must meet. A condition has either `in` or `same` |
| `select` | Compares an event value with a comma-separated setting |
| `revoke` | Removes an account link instead of starting a run |
| `example` | Sample event for the editor. It must pass the rules above |

Event fields are JSON Pointers of up to 256 bytes. `app`, `account` and each
`select` need their own `string` field. Allow at most 16 conditions and 8 KiB for
the example. Unknown keys are rejected.

## Implement the guest

`execute` receives one `main` item: `{"verified": false, "applicationId": …, "event": {…}}`.
Validate the settings again and return the item. The event is unsigned: tell users
to confirm it with an authenticated request before acting on it.

## Test

1. Run `plugin pack` to check the declaration and policy.
2. In a development link, add the node, choose **Generate example** and run the draft.
3. For real events an administrator configures the callback and links the account,
   then the flow is published. Report this step as unverified if it was not done.

[Declaration reference](https://docs.wormation.com/wormation/latest/development/plugin-auth.html)
