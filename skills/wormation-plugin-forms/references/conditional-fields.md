# Keep existing configurations working

## Choose `initial` and `default`

Use `initial` to change the value written when a user places a **new node**.
The editor falls back to `default` if `initial` is absent. If an older node
omits the key, keep its previous behavior in `execute`. The guest may receive
an omitted key even when the editor displays a default.

For example, existing nodes send a JSON body. Start new nodes in the guided
editor while keeping the old field name and the meaning of omission:

```json
{"fields":[
  {"name":"mode","label":"Input mode","type":"select","runtimeExpression":false,
   "default":"json","initial":"guided","options":[
     {"value":"guided","label":"Enter fields"},
     {"value":"json","label":"JSON"},
     {"value":"csv","label":"CSV (unavailable)","disabled":true}]},
  {"name":"title","label":"Title","type":"string","required":true,
   "showIf":{"mode":["guided"]}},
  {"name":"body","label":"Body (JSON)","type":"code","required":true,
   "showIf":{"mode":["json"]}}
]}
```

Keep both selected values enabled and valid for their respective parent
choices if using `dependsOn`. `disabled: true` belongs on an option. Reject
unavailable choices in the guest too. Never silently replace a saved value
or preselect a write. Test a new node, a saved node without `mode`, an
explicit selection and an invalid direct configuration.

## Show or hide fields

Use `showIf` for positive conditions. Each key must match one of its listed
strings. Combine keys with AND; write booleans as `["true"]` or `["false"]`.
An unresolved whole-parameter expression keeps the dependent input available.

`hideIf` (unreleased after Wormation 0.76.0) is useful when adding an exception
to an existing field. This fragment keeps Range for reads and JSON appends:

```json
{"name":"range","label":"Range","type":"string",
 "showIf":{"operation":["read","append"]},
 "hideIf":{"operation":["append"],"mode":["columns"]}}
```

The editor hides the field when **all** `hideIf` keys match, even if `showIf`
also matches. It uses field defaults for missing values. An expression-bound
key cannot satisfy `hideIf`. Hiding leaves saved values intact. In `execute`,
validate the selected operation, ignore inactive inputs and check active
required fields after rendering. Test switching back and forth.

## Share an input across resource and operation pairs

Prefer a single `operation` select with `dependsOn: "resource"` and normal
`showIf` keys when that models the API. For existing forms with separate
operation selectors, the editor also recognizes this shorthand:

```json
{"name":"comment","label":"Comment","type":"text",
 "showIf":{"resourceAction":["task.close","team.add"]}}
```

Declare `resource`, then one selector per resource named `operation` or ending
in `Operation`, such as `taskOperation` with `showIf: {"resource":["task"]}`.
The editor uses the first matching selector and its default. An actual field
named `resourceAction` takes precedence. The derived key is never written to
config. Read the selected resource and its own operation in the guest.

SDK 0.11.0 validators check that referenced keys exist. The synthetic
`resourceAction` can fail that check. For SDK-validated forms use explicit
conditions on real fields, or unique operation values like `task.close`
and `team.add` in one select. Test combinations that should stay hidden:
two independent lists of resources and actions allow every combination.
