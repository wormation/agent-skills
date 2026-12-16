---
name: wormation-plugin-forms
description: Design and verify configuration forms for compiled Wormation WASM nodes. Use when a plugin needs credential pickers, custom fields, selects, switches, dependent visibility, dynamic choices, validation or a new widget without rebuilding the Wormation Admin UI.
license: MIT
---

# Configure a compiled node

Work locally on the guest descriptor, validation code and fixtures. The
host reads a JSON string from `config-schema` and delivers it to the editor
through `ListNodeTypes`. The browser renders known controls. The WASM guest
does not run in the browser. Edit the guest source and rebuild the component;
don't modify the web application for a supported field.

## Map the requested behavior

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

- `string` is a text input, `boolean` a switch, `select` uses static label/value
  pairs. `keyValue` stores rows like `[{"name":"language","value":"en"}]`.
  Several `showIf` keys are AND conditions. Keep the serialized form under 32 KiB.
- Apply defaults and validate again in `execute`. For the example, require a
  nonblank prefix only in custom mode. Ignore stale hidden values in standard
  mode. A successful save does not establish that the guest accepts the config.
- Under WIT `wormation:node@0.2.0`, `output-ports` controls connections.
  There is no guest callback for browser events, fetching choices or live
  validation. An unknown field type may show a label without an input.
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
`http_credential` and the requested host. Reserve that name in guest forms.
Offline `plugin test` cannot verify the tenant's picker.

For tenant packages, define `credential_types` and `credential_bindings`
in the manifest for service-specific fields. Bind only the kinds that need the
picker. `required` defaults to true. Each declared field has `name`, `label`
and `secret`. Keep tokens and passwords secret. Do not mix this with the generic
HTTP grant. The picker depends on approval of both the host and type.
Bound nodes offer inline creation and, with `test_path`, a connection test.
Unbound nodes have no picker. Optional selections must be clearable.
For a type without `origin` (`tenant_hosts` or `hosts_from_credentials`), the
editor adds a required *Service URL* field. Don't add a guest field for the
credential's URL. Put connection settings (region, account, store)
into the credential type as public fields, with `options` for a select, and set
`expose = true`; the guest reads them from `config.credential`, so the node form
keeps only per-node settings. Give connection fields a `description` and a
neutral `placeholder`, and use `service_url` to name the URL the way the vendor
does (e.g. "REST endpoint").

For independent plugins sharing accounts on v0.23.0+, bind the consumer's
node kinds to the provider's type ID in `credential_bindings`. Keep the
credential picker. Define fields and destination policy only in the provider.
Check provider approval and each consumer's access if accounts are missing.

## Verify both layers

1. Build the component. Use `wormation-server plugin test plugin.wasm --items
   items.json --config config.json` for each case. With input `[{"name":"Ada"}]`
   expect `Hello Ada` by default, `WELCOME ADA` for custom `Welcome` with
   uppercase on, `Hello Ada` after returning to standard with the old prefix
   and uppercase off, and a configuration error for a blank custom prefix.
2. Give the user an editor checklist for an existing test node: expected
   controls, visibility after toggling, values after reopening a saved draft,
   picker availability and output for each case.
3. Report local results separately from editor behavior. Mark any editor
   checks without evidence as unverified.

[Wormation plugin documentation](https://docs.wormation.com/wormation/latest/plugins.html)
