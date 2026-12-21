---
name: wormation-plugin-forms
description: Design and verify configuration forms for compiled Wormation WASM nodes. Use for credential picker placement and field order, SDK 0.3.0 field builders, schema validation, conditional fields, paging, HTTP response options, ordered query parameters, expression templates, connection presets, shared provider bindings and questions about dynamic choices or new widgets.
license: MIT
---

# Configure a compiled node

Work locally on the guest descriptor, validation code and fixtures. The
host reads a JSON string from `config-schema` and delivers it to the editor
through `ListNodeTypes`. The browser renders known controls. The WASM guest
does not run in the browser. Edit the guest source and rebuild the component;
don't modify the web application for a supported field.

## Put credentials first

**Show the credential picker before every node configuration field.** Use
this reading and keyboard order in the sidebar and expanded inspector:

1. **Connection** — choose or create the saved credential.
2. **Resource**, then **Operation**.
3. Required identifiers, payload and other request inputs.
4. Optional settings such as paging and output.

Skip unused steps. Declare the credential binding in the manifest. The
editor places one host-managed picker first, even when several credential
types are allowed or the host appends the picker to the raw descriptor.
An unbound kind has no picker. Never add `credential` to the guest schema.
Preserve the relative order of existing guest fields and keep the selected
connection when the user changes operation.

## Choose shared fields

Check the locked SDK and guest world. SDK 0.3.0 adds optional helpers for
both `plugin` (protocol 0.2.0) and `plugin-v3` (protocol 0.3.0). Keep the
existing guest bindings and manifest protocol. A default guest still omits
`protocol` and `execution`. The helpers grant no execution capabilities.
Mix generated fields with hand-written JSON, or keep JSON on older SDKs.

Use `description` for persistent help and `placeholder` for an example.

| Intent | Rust `Field::` | JavaScript / Python | Output |
|---|---|---|---|
| Single line, multiline, code | `text`, `multiline`, `code` | same | `string`, `text`, `code` |
| Number, switch, ordered rows | `number`, `switch`, `pairs` | `number`, `toggle`, `pairs` | `number`, `boolean`, `keyValue` |
| Choices | `select`, `resource`, `operation` | same | `select` with `option(value, label)` entries |
| Required ID, JSON payload | `identifier`, `payload` | same | required `string`, `code` containing text |
| Query parameters | `query_parameters` | `queryParameters` / `query_parameters` | ordered `keyValue` rows; repeated names are valid |

`resource` and `operation` set `runtimeExpression: false` by default. When
migrating a selector that accepts expressions, preserve its original flags
with `select`. Keep stored option values stable even when labels change.

### Local operation search (SDK 0.4.0, Wormation 0.53+)

For large forms, filter a single literal Operation by the preceding literal
Resource. For example, with the JavaScript forms module `f`:

```js
const fields = [
  f.resource([f.option("issues", "Issues"), f.option("pulls", "Pull requests")]),
  f.searchable(f.dependsOn(f.operation([
    f.dependentOption("list", "List", ["issues", "pulls"]),
    f.dependentOption("review", "Review request", ["pulls"], ["PR"]),
  ], { required: true }), "resource")),
];
f.schema({ fields });
```

In Python use `dependent_option`, `depends_on` and `searchable`. In Rust use
`dependent_option` with parent and alias slices and chain `.depends_on("resource").searchable()`.
Declare `dependent-choices` in this kind's protocol 0.3.0 `requires`; verify the
packer and fleet support it. Search alone needs no additional permission.
Search filters locally by parent, then matches words in labels, values and
aliases. Keep `showIf` for action inputs. Leave writes unselected and require
an action-specific confirmation. On a parent change, test that a shared choice
survives and an invalid choice clears. Verify that direct saves reject bad
pairs. Keep manual identifiers available without any network calls.

### Explicit connection lookups (SDK 0.4.0, Wormation 0.53+)

Use the shared `fixtures/lookups.json` form. Keep a normal string input,
for example `{"type":"string","name":"branch","label":"Branch","lookup":"branches","lookupParent":"repo"}`.
Declare a preceding string `repo` with `lookup: "repositories"`. Use
`Field::lookup` or `lookup(field, profile, parent)` and the corresponding
`lookup:repositories:repo` and `lookup:branches:branch:repo` requirements
in the protocol 0.3.0 manifest. `labels` and `labelIds` use the same parent.
Forgejo profiles use a saved `forgejoApi` account; the `projects` example
uses an origin-bound HTTP Bearer account and `/api/projects`.

Require separate per-field grants. The installed host resolves the GET,
credential and projection in a worker. For MCP, obtain fresh consent for
`lookup_plugin_choices`. Keep manual entry and expressions available. Test
denial, paging, a stale reply after changing the parent and zero calls on
reopen. Never send a caller-defined endpoint or secret to the picker.

## Build the same form in each language

These examples produce equivalent JSON. With a bound account the editor
starts with **Connection → Operation → Project**. The guest fields start
with Operation because the host supplies Connection. **Create** requires a
request body. **List** ignores a retained body and shows Offset only when Return all
pages is off. `paging` adds an `operation` condition to the supplied fields;
the guest implements pagination and limits.

The examples mark query rows for per-item rendering. For the default
`plugin` world or a guest without the `expressions` capability, omit the
`templates` wrapper or `.templates()` call and keep the query field.

### JavaScript

```js
import * as f from "@wormation/plugin-sdk/forms";
const configSchema = JSON.stringify(f.schema({ fields: [
  f.operation([f.option("list", "List"), f.option("create", "Create")], { default: "list" }),
  f.identifier("project", "Project"),
  f.when(f.payload("body", { required: true }), "operation", ["create"]),
  f.templates(f.queryParameters("query")),
  ...f.paging([
    f.toggle("all", "Return all pages", { default: false }),
    f.when(f.number("offset", "Offset", { default: 0 }), "all", ["false"]),
  ], ["list"]),
]}));
```

### Python

```python
import json
from wormation_plugin_sdk import forms as f

fields = [
    f.operation([f.option("list", "List"), f.option("create", "Create")], default="list"),
    f.identifier("project", "Project"),
    f.when(f.payload("body", required=True), "operation", ["create"]),
    f.templates(f.query_parameters("query")),
    *f.paging([
        f.toggle("all", "Return all pages", default=False),
        f.when(f.number("offset", "Offset", default=0), "all", ["false"]),
    ], ["list"]),
]
config_schema = json.dumps(f.schema({"fields": fields}), ensure_ascii=False, separators=(",", ":"))
```

In JavaScript and Python, keep this code at module scope. Return the resulting
string from `descriptors()` to avoid spending WASM fuel rebuilding static forms.

### Rust

Enable `forms` alongside `guest` or `guest-v3` and depend on `serde_json`.
`paging` takes unrendered fields and returns rendered values.

```rust
use serde_json::json;
use wormation_plugin_sdk::forms::{Field, option, paging, schema};

fn config_schema() -> Result<String, String> {
    let mut fields = vec![
        Field::operation(vec![option("list", "List"), option("create", "Create")])
            .default_value("list").render(),
        Field::identifier("project", "Project").render(),
        Field::payload("body").required(true).when("operation", &["create"]).render(),
        Field::query_parameters("query").templates().render(),
    ];
    fields.extend(paging(vec![
        Field::switch("all", "Return all pages").default_value(false),
        Field::number("offset", "Offset").default_value(0).when("all", &["false"]),
    ], &["list"]));
    Ok(schema(json!({"fields": fields}))?.to_string())
}
```

For large Rust catalogues validate the exact schema in a native test before
packing. The guest can then serialize it once within the descriptor fuel limit.

## Configure protected actions

Leave `fields` empty for `protectedHttp`. An administrator binds a dedicated
connection, concrete target and separate protected input or new destination.
The host supplies `credential`, `binding` and `confirm` selectors to editors.
Changing target requires fresh confirmation. Never put secret fields, custom
paths, expressions or a raw data switch on these forms. Require rebinding
after a tenant import. An uncertain write needs operator reconciliation.
For scoped Forgejo groups, the administrator binds exactly one action from
the `protectedHttp` array. Use the host selectors even for projected reads.
Check the actor and receiver for federation. Keep GPG challenges and external
proofs in their separate protected credentials.

## Offer the full HTTP response

The `body` payload above is for the outgoing request. By default, return the
parsed API data directly, so the next node can read `{{ $json.id }}`. Split
top-level arrays once and preserve nested fields, including a service's own
`body`. If users need status and headers, add this optional output setting
after the request fields, matching HTTP Request v2:

```json
{"name":"useRawData","label":"Raw data (full response)","type":"boolean",
 "widget":"checkbox","default":false,"runtimeExpression":false,
 "description":"Include status, headers and body in one item per request."}
```

Implement the switch in `execute`. Test omission and `false` with a two-order
array (two items), then `true` (one item with the array under `body`). Reject
the string `"false"`. Keep existing output selectors and saved values working
when editing a released form.

## Validate the descriptor and the request

- Pass the complete schema object, including existing metadata, to `schema`.
  It returns the checked object. Inspect the error path, e.g. `fields[2].default`:
  Rust returns `Err`, JavaScript throws `Error`, Python raises `ValueError`.
- Use unique field keys; `credential` and `$expressions` belong to the host.
  Supply a nonempty label, a supported control and a correctly typed default.
  Selects need unique string values. A default must match a value, including
  `""` when explicitly offered. Preserve `false`, `0`, `""` and omission.
- `when` adds `showIf` conditions. Use a nonempty array of **strings** for
  every key, including `["false"]` for a boolean. Keys combine with AND,
  values within a key with OR. Reject unknown references and cycles. When
  the controlling value is an expression, validate after it resolves.
- Keep the compact serialized schema at most **32 KiB of UTF-8**. In `execute`
  apply defaults for omitted inputs, validate active values and ignore hidden
  settings. `payload` creates a code editor; parse and validate the JSON before
  writing. Test Create → List with a retained body and repeated query names.

## Choose the expression behavior

Distinguish these three values in the implementation and tests:

- A fixed value such as `"operation":"list"` stays in the node config.
- A **per-item template** such as `{"name":"tag","value":"{{ $json.tag }}"}`
  stays in the query rows. `templates` sets `expression` and, for key-value
  rows, `templateKeyValues`. Preserve row order and duplicate keys. The
  default world has no `host.render` import. Marking a template alone
  cannot evaluate it.
- A **whole-parameter expression** such as `"$expressions":{"offset":"{{ $json.start }}"}`
  is a separate binding resolved once per node attempt. Only offer it when
  the host derives `runtimeType`. Fields marked `expression: true` or
  `runtimeExpression: false` are excluded. Never put individual query rows
  in `$expressions`.

## Keep hand-written fields working

Use unique field names, readable labels and defaults with matching JSON types.
Serialize the following object once, using the guest's binding conventions:

```json
{
  "fields": [
    {"name":"mode","label":"Greeting mode","type":"select","default":"standard",
     "options":[{"value":"standard","label":"Standard"},{"value":"custom","label":"Custom"}]},
    {"name":"prefix","label":"Custom prefix","type":"string","showIf":{"mode":["custom"]}},
    {"name":"uppercase","label":"Uppercase","type":"boolean","default":false}
  ]
}
```

- Apply defaults and validate again in `execute`. For the example, require a
  nonblank prefix only in custom mode. Ignore stale hidden values in standard
  mode. A successful save does not establish that the guest accepts the config.
- In both worlds, `output-ports` controls the node's output ports.
  There is no guest callback for browser events, fetching choices or live
  validation. An unsupported field may show a diagnostic. Preserve its value.
  For a finite choice set use conditional selects. For a novel widget or
  live data, explain the required host renderer or authorized lookup API.
  Don't invent a schema property or inject browser code.

## Render a field per item (protocol 0.3)

Declare `expressions` in the descriptor and manifest. Mark each renderable
field `expression: true` and leave `runtimeExpression` enabled. Ask the host
to render the field by name with the original input port and global index.
Decode the returned JSON once; preserve numbers, booleans and explicit
empty strings. A missing setting may use a literal or `{{ $json.title }}`
default. Test omission, explicit empty, a missing property and index 15 in
a second batch window. Never evaluate guest-supplied expression strings.

Keep credential selectors, `approvalNodeId` and `channelId` fixed. For an
approval notification, require a dedicated credential binding and let the
host substitute the channel in the reviewed path. Keep webhook URLs and bot
tokens in secret credential fields, never in the form or its defaults.

## Separate credentials from node settings

For an API key, use the saved credential editor. A masked or hidden config
field still stores its value in the flow. The host injects the
optional `credential` picker for every kind after a tenant admin grants
`http_credential` and the requested host. Reserve `credential` and
`$expressions` in guest forms.
Offline `plugin test` cannot verify the tenant's picker.

For tenant packages, define `credential_types` and `credential_bindings`
in the manifest for service-specific fields. Bind only the kinds that need the
picker. `required` defaults to true. Each declared field has `name`, `label`
and `secret`. Keep tokens and passwords secret. Do not mix this with the generic
HTTP grant. Check type approval and any required destination approvals.
Bound nodes offer inline creation and, with `test_path`, a connection test.
Offer **Anonymous** only for optional bindings. In the credential editor,
show the destination or Service URL first, then authentication fields and
public account settings.

### Generate a plugin-owned connection

Call `connection` in a build script. Rust takes `forms::connection(&spec)?`
with a `serde_json::Value`; JavaScript and Python take `f.connection(spec)`.
Use only metadata. `fields` maps **auth roles** to name, label, description
or placeholder overrides. The preset assigns secrecy. Never supply credential
values or secret defaults.

| `kind` | Additional input | Auth roles |
|---|---|---|
| `bearer` | — | `token` (secret) |
| `header` | `header`, e.g. `X-Api-Key` | `value` (secret; default field name `api_key`) |
| `basic` | — | `username` (public), `password` (secret) |
| `oauth2_client_credentials` | fixed HTTPS `token_url`, optional `scope` | `client_id` (public), `client_secret` (secret) |

For a shop, store the URL, token and default store in Credentials. Ask for
the SKU and optional store override on the node. Example build step:

```python
from wormation_plugin_sdk import forms as f

fragment = f.connection({
    "kind": "bearer", "id": "shop", "label": "Shop", "kinds": ["shop.product"],
    "service_url": {"label": "Shop URL", "path": True},
    "fields": {"token": {"label": "Shop access token"}},
    "public_fields": [{"name": "store", "label": "Default store", "required": False}],
    "expose": True,
})
```

Merge the returned `credential_types` and `credential_bindings` into the
source manifest before packing. Choose exactly one destination input:

- `service_url` describes the host-managed URL field. Set `path` to true
  for a base path. Declare `hosts_from_credentials` for the selected
  credential's destination or `tenant_hosts` for administrator-listed hosts.
- `origin` is a fixed HTTPS origin without a path. List its exact host in `hosts`.

List the OAuth token host too. Use `test_path` only for a safe relative GET.

`expose` defaults to false. Enable it only if the guest needs the public
connection: `config.credential` then includes the local type ID, origin,
URL and **all** public fields. `public_fields` supports up to eight extra
settings, with optional string defaults and `options` for a select.
The host handles secrets and authentication.

### Bind a shared account

For independent plugins sharing accounts, define the fields and destination
policy once in a data-only provider. Use `provider` in **each consumer's**
build script. Pass the full `id@version#sha256` printed when packing the
provider, plus `types` and `kinds`. For example:

```js
import { provider } from "@wormation/plugin-sdk/forms";
const productBinding = pin => provider({
  pin, types: ["shop"], kinds: ["shop.product"],
});
```

This returns only `requires_provider` and `credential_bindings`. Compare the
parsed manifest with the generated fragment and use `plugin pack` with
`--provider-manifest`. Check provider approval and each consumer's access
separately. The SDK checks metadata; the packer checks the complete manifest,
including URLs, headers, destination policy and the provider contract.

## Verify both layers

1. Build the component. Use `wormation-server plugin test plugin.wasm --items
   items.json --config config.json` for each case. With input `[{"name":"Ada"}]`
   expect `Hello Ada` by default, `WELCOME ADA` for custom `Welcome` with
   uppercase on, `Hello Ada` after returning to standard with the old prefix
   and uppercase off, and a configuration error for a blank custom prefix.
2. In the sidebar and expanded inspector, check that the credential picker
   comes first visually and in Tab order. Expect one picker for a bound kind
   and none for an unbound kind. Switch operations and reopen a saved draft:
   confirm the selected account, visible fields, remaining field order and
   output for each case. Include these checks in the operator handoff.
3. Report local results separately from editor behavior. Mark any editor
   checks without evidence as unverified.

[Wormation plugin documentation](https://docs.wormation.com/wormation/latest/plugins.html)
