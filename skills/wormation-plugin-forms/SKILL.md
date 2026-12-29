---
name: wormation-plugin-forms
description: Design and verify configuration forms for compiled Wormation WASM nodes. Use for credential picker placement, field order, SDK field builders, schema validation, conditional fields, defaults, Add option groups, column filters, column mapping and upserts, time zone pickers, paging, HTTP response options, ordered query parameters, expression templates, connection presets, OAuth access levels, shared provider bindings, searchable or dependent choices, public ID pickers, scoped service lookups, bracketed paging parameters and new widgets.
license: MIT
---

# Configure a compiled node

Work locally on the guest descriptor, validation code and fixtures. The
host reads a JSON string from `config-schema` and delivers it to the editor
through `ListNodeTypes`. The browser renders known controls. The WASM guest
does not run in the browser. Edit the guest source and rebuild the component;
don't modify the web application for a supported field.

## Open references when needed

Read a file only when its condition applies.

| Read | When |
|---|---|
| [fields.md](references/fields.md) | Choosing a builder or property, fixing a schema error or changing a released form |
| [conditional-fields.md](references/conditional-fields.md) | Set new-node defaults, disable choices or show and hide inputs by resource and operation |
| [optional-settings.md](references/optional-settings.md) | Group optional controls under **Add option** and handle omitted or cleared settings |
| [column-filters.md](references/column-filters.md) | Let users add column/value filters with per-item expressions |
| [examples.md](references/examples.md) | Writing a form with operations, paging or a payload |
| [choices-and-lookups.md](references/choices-and-lookups.md) | Options are searchable, depend on another field or come from a service, including routes selected by connection, operation or store |
| [column-mapping.md](references/column-mapping.md) | Load destination columns, map inputs by name, choose a match column for upserts or handle changed headers |
| [expressions.md](references/expressions.md) | A field accepts expressions or templates |
| [credential-forms.md](references/credential-forms.md) | Defining account fields, selectable OAuth permissions, OAuth lookups, shared accounts or protected actions |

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
An unbound kind has no connection picker. Never add `credential` to the guest schema.
Preserve the relative order of existing guest fields and keep the selected
connection when the user changes operation.

## Always follow

- **Never put secrets in node settings.** Masked and hidden fields still store
  their value in the flow. Use a credential.
- **Validate again in `execute`.** Apply defaults for omitted inputs, check
  active values and ignore retained hidden settings. A successful save does not
  mean that the guest accepts the config.
- **Leave writes unselected** in an operation list, and never repeat a write
  automatically after a lost reply.
- **Keep field names, option values and defaults stable** in a released form.
  Installed versions stay available to pinned flows.
- **Do not invent schema properties or inject browser code.** The guest has no
  callback for editor events, choices or live validation. For a new widget,
  explain that the host must support it first.

## Choose the fields

SDK 0.13.0 is current and adds OAuth 1.0a connections and shared lookups. Four-parent lookups require Wormation 0.68.0+.
For public IDs use `publicHost` on an unbound kind with Wormation 0.71.0+
throughout. SDK 0.10.0 validates these declarations. See the public GET
example in [choices and lookups](references/choices-and-lookups.md).
Check the lockfile first. The optional `forms` helpers
work in both worlds since 0.3.0. Searchable and dependent choices and built-in
lookup helpers arrived in 0.4.0. For a service-specific picker, SDK 0.6.0 adds
`with_lookup` (`withLookup` in JavaScript). It checks a top-level `lookups`
map. The worker needs protocol 0.3.0 and Wormation 0.62.0+. For scoped
alternatives and bracketed parameters use SDK 0.7.0 and Wormation 0.67.0+
throughout, including CI. Give every route its own `choices:<key>` grant,
even when several routes fill the same field. Preserve the
existing guest world on an SDK-only upgrade.

Use a select for a fixed set, `string` for one line, `text` for several, `code`
for JSON, `number`, `boolean` and `keyValue` for ordered rows. Put persistent
help in `description` and an example in `placeholder`.

Column mapping, `columnFilters`, `optionGroup` and `hideIf` require
Wormation 0.77.0+. For older targets use manual JSON for column
mapping, ordinary template pairs for filters, inline optional controls
and positive `showIf` conditions. Test the guest with saved configurations.

## Build the same form in each language

A hand-written schema works everywhere. Serialize it once, at module scope in
JavaScript and Python:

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

Require a nonblank prefix only in custom mode and ignore a stale one in standard
mode. For the same List/Create form with SDK builders in all three languages, see
the examples reference.

## Offer the full HTTP response

By default, return the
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
