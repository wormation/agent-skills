# Field builders and schema rules

Which builder or property to use and what the host accepts. Builders need
SDK 0.3.0 or later; current is 0.11.0. Hand-written JSON needs the same host
support as the equivalent generated fields.

## Choose a builder

Import `wormation_plugin_sdk::forms` (Rust feature `forms`),
`@wormation/plugin-sdk/forms` or `wormation_plugin_sdk.forms`. The helpers work
with both guest worlds, keep the protocol unchanged and grant no capabilities.
Mix generated fields with hand-written JSON when useful.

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

JavaScript and Python take settings such as `required`, `default`, `description`
and `placeholder` as the last argument or as keywords. Rust chains
`.required(true)`, `.default_value(…)`, `.description(…)` and `.placeholder(…)`,
then `.render()`.

## Choose how a field appears

Start with a supported field type. Add `widget` to the rendered JSON when
you need a different control. Keep the underlying value type stable.

```json
{"fields":[
  {"name":"includeArchived","label":"Include archived records","type":"boolean",
   "widget":"checkbox","default":false,"runtimeExpression":false},
  {"name":"zone","label":"Display time zone","type":"string",
   "widget":"timezone","clearable":true,"runtimeExpression":false,
   "description":"Leave blank to use UTC."}
]}
```

- A boolean normally renders as a switch. Use `checkbox` for an explicit
  opt-in. The guest still receives a boolean. Validate any required
  confirmation against the current operation before executing it.
- The current editor renders `timezone` as a searchable IANA time zone
  picker. `clearable: true` adds a clear button that writes `""`. In this
  example the guest must apply UTC on omission or `""` and validate other
  names. A plugin receives no automatic flow-default option from the widget.
  Treat this as an editor enhancement. Check the target editor and support
  plain text input on older versions.
- For ordered `keyValue` fields, choose ordinary pairs for repeated keys,
  `columnFilters` for filter rows or `columnMapping` for values mapped to
  ordered destination columns. The latter two require a post-0.76.0 editor.

## Stay within the schema rules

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
- `number` has no integer, minimum or maximum setting. State the range in
  `description` and reject other values in `execute`.
- Keep the compact serialized schema at most **32 KiB of UTF-8**. In `execute`
  apply defaults for omitted inputs, validate active values and ignore hidden
  settings. `payload` creates a code editor; parse and validate the JSON before
  writing. Test Create → List with a retained body and repeated query names.

Serialize static schemas once at module scope in JavaScript and Python. For
large Rust catalogues validate the schema in a native test. Both save WASM fuel.

## Change a released form

Compare the parsed old and new schema. Preserve field names and order, stored
option values, defaults, `showIf` and expression flags. Labels can change.
Renaming a field or removing an option breaks saved nodes: release a new package
version and document the change.

[Runtime forms](https://docs.wormation.com/wormation/latest/development/sdk.html#runtime-plugin-forms)
