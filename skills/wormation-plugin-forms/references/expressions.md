# Expressions in fields

How saved expressions reach the guest and who evaluates them. Per-item
rendering needs protocol 0.3.0; whole-parameter expressions work in both worlds.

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

## Render a field per item

Requires protocol 0.3.0.

Declare `expressions` in the descriptor and manifest. Mark each renderable
field `expression: true`, with `.templates()` in Rust or `templates(field)` in
JavaScript and Python, and leave `runtimeExpression` enabled. Ask the host
to render the field by name with the original input port and global index.
Decode the returned JSON once; preserve numbers, booleans and explicit
empty strings. A missing setting may use a literal or `{{ $json.title }}`
default. Test omission, explicit empty, a missing property and index 15 in
a second batch window. Never evaluate guest-supplied expression strings.

Keep credential selectors, `approvalNodeId` and `channelId` fixed. For an
approval notification, require a dedicated credential binding and let the
host substitute the channel in the reviewed path. Keep webhook URLs and bot
tokens in secret credential fields, never in the form or its defaults.

## Accept JSON with expressions inside

Since Wormation 0.29, set `jsonTemplate: true` on a `code` field that also has
`expression: true`. The host parses the saved JSON first and then evaluates the
expressions inside its strings, so values cannot break the JSON syntax:

```json
{"name":"payload","label":"JSON payload","type":"code","expression":true,"jsonTemplate":true}
```

For `{"title":"{{ $json.title }}","count":1}` the guest calls `render("payload", source)`
and receives an object. The builders have no helper for `jsonTemplate`; set the
key on the rendered field. Quote every expression
inside the JSON. The whole field can also be one unquoted expression such as
`{{ $json.data }}`, which keeps its result type. Without `jsonTemplate`, parse and validate the rendered text yourself.

[Expression reference](https://docs.wormation.com/wormation/latest/development/expressions.html)
