---
name: wormation-plugin-forms
description: Design and verify configuration forms for compiled Wormation WASM nodes. Use when a plugin needs credential pickers, custom fields, selects, switches, dependent visibility, dynamic choices, validation or a new widget without rebuilding the Wormation Admin UI.
license: MIT
---

# Configure a compiled node

Inspect the guest descriptor and the target Wormation version. The 0.15.0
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

## Separate credentials from node settings

For an API key, use the saved credential editor. A masked or hidden config
field still stores its value in the flow. On 0.15.0 the host injects the
optional `credential` picker for every kind after a tenant admin grants
`http_credential` and the requested host. Reserve that name in guest forms.
Check the picker in the enabled tenant, not with offline `plugin test`.

On v0.17.0+ tenant packages, define `credential_types` and `credential_bindings`
in the manifest for service-specific fields. Bind only the kinds that need the
picker. `required` defaults to true. Each declared field has `name`, `label`
and `secret`; only a Basic username is public. Do not mix this with the generic
HTTP grant. Verify the approved host and type in Manage capabilities. Use +
on a bound node, confirm the version and destination, test if `test_path` is
present and save. Check that unbound nodes have no picker and that an optional
selection can be cleared. A new package version needs a new credential.
For a type without `origin` (`tenant_hosts` or `hosts_from_credentials`), the
editor adds a required *Service URL* field. Don't add a guest field for the
credential's URL. On v0.22.0+ put connection settings (region, account, store)
into the credential type as public fields, with `options` for a select, and set
`expose = true`; the guest reads them from `config.credential`, so the node form
keeps only per-node settings. Give connection fields a `description` and a
neutral `placeholder`, and use `service_url` to name the URL the way the vendor
does (e.g. "REST endpoint"). On older hosts keep a base URL config field and
explain that it must match the selected credential.

## Verify both layers

1. Build the component. Use `wormation-server plugin test plugin.wasm --items
   items.json --config config.json` for each case. With input `[{"name":"Ada"}]`
   expect `Hello Ada` by default, `WELCOME ADA` for custom `Welcome` with
   uppercase on, `Hello Ada` after returning to standard with the old prefix
   and uppercase off, and a configuration error for a blank custom prefix.
2. When installation is requested, upload a new package version in a test tenant
   and enable it. Save any open draft and reload the editor. Verify controls,
   toggle dependencies, save, reopen and execute. Keep the old version enabled
   to check that an existing draft stays pinned. Directory plugins instead
   require a restart on the server and every worker.
3. Report observed editor and worker behavior separately. If only CLI access
   is available, state which browser checks remain unverified.

[Wormation plugin documentation](https://docs.wormation.com/wormation/latest/plugins.html)
