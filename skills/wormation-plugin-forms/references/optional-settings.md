# Group optional settings under Add option

Use `optionGroup` for settings that users rarely change, such as paging or
output formatting. This is an editor feature introduced after Wormation
0.76.0. It adds no manifest capability.

```json
{"fields":[
  {"name":"operation","label":"Operation","type":"select","default":"list",
   "runtimeExpression":false,"options":[
     {"value":"list","label":"List records"},{"value":"count","label":"Count records"}]},
  {"name":"limit","label":"Page size","type":"number","default":25,
   "optionGroup":"Paging","runtimeExpression":false,"showIf":{"operation":["list"]}},
  {"name":"offset","label":"Start at","type":"number",
   "optionGroup":"Paging","runtimeExpression":false,"showIf":{"operation":["list"]}},
  {"name":"includeArchived","label":"Include archived","type":"boolean",
   "optionGroup":"Visibility","runtimeExpression":false,"default":false}
]}
```

Give related fields the same nonblank group label and visibility conditions.
Use optional `select`, `number` or `boolean` fields and set
`runtimeExpression: false`. Required fields, expressions, lookups, dependent choices and
confirmations belong in the main form.

The keys stay at the top level. For the example above:

| Action | Saved configuration |
|---|---|
| Place a new node | `{"operation":"list"}` |
| Add **Paging** | `{"operation":"list","limit":25,"offset":null}` |
| Enter zero | `{"operation":"list","limit":25,"offset":0}` |
| Remove **Paging** | `{"operation":"list"}` |

Adding a group initializes each field from `initial`, then `default`, then
`null`. Any existing member key opens its group, even when its value is
`false`, `0` or `null`. Removing a group deletes its keys. Switching to
Count hides Paging and can leave its values in the draft.

In `execute`, handle absent and cleared settings explicitly. For this API,
use a page size of 25 for missing or null `limit`, reject nonpositive sizes,
omit a missing or null offset and accept zero. Ignore paging for Count.
Test a partially populated older configuration and make sure removing
Paging preserves Visibility.
