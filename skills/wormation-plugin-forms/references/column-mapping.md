# Map input values to destination columns

Use `columnMapping` when a service can return the complete, ordered list of
destination column names in one GET. The editor lets users drag input fields
or enter values and expressions. The guest implements the write and decides
how to match existing records.

**Compatibility (unreleased):** Wormation 0.76.0 lacks this widget.
Use protocol 0.3.0 and check the packer, CI verifier, server,
editor and all workers for support. SDK 0.11.0 lookup helpers require string
targets. Use a compatible SDK or hand-written JSON checked by a compatible
packer. Refresh older copies of `plugin_lab.py` if they reject the mapper.

## Declare the field and lookup

For example, `GET /tables/orders/columns` returns
`{"columns":[{"name":"ID"},{"name":"Notes"},{"name":"Status"}]}`.
Declare the table ID before the mapper. Keep both write operations unselected.

```json
{
  "fields": [
    {"name":"operation","label":"Operation","type":"select","required":true,
     "runtimeExpression":false,"options":[
       {"value":"append","label":"Append row"},
       {"value":"upsert","label":"Append or update row"}]},
    {"name":"table","label":"Table ID","type":"string","required":true},
    {"name":"columns","label":"Values to send","type":"keyValue","required":true,
     "widget":"columnMapping","expression":true,"templateKeyValues":true,
     "matchOperation":"upsert","showIf":{"operation":["append","upsert"]}}
  ],
  "lookups": {
    "columns":{"path":"/tables/{table}/columns","items":"/columns",
               "label":["/name"],"value":"/name"}
  }
}
```

- For this connection-backed example, bind a supported credential. Declare
  `http` and `expressions` in the guest and include both plus `choices:columns`
  in the kind's manifest `requires`. Approve the lookup separately.
- Put the route in `lookups.columns`. The host supplies `lookup: "declared"`
  and parent metadata to the editor. Omit `lookup` and `lookupParent` from
  the guest field.
- Project the column name as the choice **value**. Preserve destination order.
  Avoid search and paging: the mapper needs one complete response. An unpaged
  lookup returns at most 100 choices and may hit the byte limit sooner.
- `matchOperation` names one exact `operation` value. Omit it for append-only
  forms. Here **Column to match on** appears only for `upsert`.

## Read the saved mapping

Selecting **Load columns** fetches choices without changing the draft. If the
user maps ID and Status and chooses ID for matching, the saved config includes:

```json
{
  "operation":"upsert",
  "table":"orders",
  "columns":[
    {"name":"ID","position":0,"value":"{{ $json.id }}","match":true},
    {"name":"Status","position":2,"value":"Open","match":false}
  ]
}
```

`position` is zero-based in the full destination list. Notes is unmapped,
so Status keeps position 2. A blank non-match field drops out of the array.
`match` is optional. A selected match column can still have a blank value
while the user edits the draft.

Removing a mapping leaves other positions unchanged. **Add column** restores
an empty input. Treat omitted entries as untouched cells, including when a
row ID selects the target for an update. Validate that update ID separately.
Require at least one mapping for a write and reject an upsert if the match
column was removed.

Before writing in `execute`:

1. Validate the selected operation and the raw mapping. Require unique,
   nonblank literal names, distinct nonnegative integer positions, string
   templates and an optional boolean `match`. Reject names containing `{{`.
2. Verify each name at its saved position against the current destination.
   Stop on stale or ambiguous columns. The editor lookup is separate from
   execution. Use the service's schema or version checks to prevent a write
   to a different column after a reorder.
3. Call `render("columns", source)` for each input using its original port
   and global index. Decode the JSON once. Validate rendered values against
   the service's types and preserve unmapped cells.
4. For `upsert`, require exactly one match column with a nonblank rendered
   key. Reject ambiguous matches. For `append`, ignore retained match flags.

## Keep a fallback and test changes

Keep manual JSON input available for denied lookups or wide tables. When
adding a mode selector to an existing JSON form, use `default: "json"` for
saved nodes and `initial: "columns"` for new ones. Add the mode to `showIf`
on the mapper, hide the old field in column mode and ignore inactive inputs.

Test a denied lookup, duplicate or empty names, skipped rows, truncation and
a continuation token. None should replace saved mappings. Change the table
and refresh. For moved or removed columns, verify the editor asks before
applying the new order or dropping mappings. Reopen the draft and test
upsert → append, a blank match key and a stale mapping that must send no write.

## Optional spreadsheet range

Only for an API that accepts A1 ranges, declare an earlier literal string
field `tab` and add `"query":{"ranges":{"a1Header":"tab"}}` to the route.
For `Sam's Orders` the worker sends `'Sam''s Orders'!1:1` as one encoded
query value. This selects row 1 and requires `host:plugin-a1-header-choices-v1`.
Adapt `items`, `label` and `value` to the API's response. A table metadata
endpoint like the example above needs no A1 parameter.
