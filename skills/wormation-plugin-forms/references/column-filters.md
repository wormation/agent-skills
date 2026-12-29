# Add column filters to a read operation

Use `widget: "columnFilters"` when each filter compares a column with a
value. The editor adds **Add filter** and expression controls for both
cells. The plugin defines comparison and combination rules. For operators
other than equality, declare their meaning explicitly in the guest and form.

This widget requires a post-0.76.0 editor. Use protocol 0.3.0 and declare
`expressions` in the guest and manifest for per-item rendering. The widget
itself needs no lookup permission.

```json
{"fields":[
  {"name":"filters","label":"Filters","type":"keyValue","widget":"columnFilters",
   "expression":true,"templateKeyValues":true,"default":[],
   "description":"Compare each column with its value. Leave empty to list all records."},
  {"name":"combine","label":"Match","type":"select","runtimeExpression":false,
   "default":"all","options":[
     {"value":"all","label":"All filters"},{"value":"any","label":"Any filter"}]}
]}
```

Example saved configuration:

```json
{"filters":[
  {"name":"Status","value":"Open"},
  {"name":"{{ $json.column }}","value":"{{ $json.expected }}"}
],"combine":"all"}
```

1. Call `render("filters", source)` once per input with its original port
   and global index. Decode the returned JSON array. For
   `{"column":"Priority","expected":0}` the second row has name `Priority`
   and numeric value `0`.
2. Validate each rendered name against allowed columns. Check supported
   value types, reject incomplete rows and preserve `false`, zero, order
   and repeated names. Use the service's structured filter API or bound
   parameters. Never splice user values into a query string.
3. Implement `all` and `any` in the guest or translate them to the service's
   API. Reject other modes. In this example `[]` means no filtering.
   A malformed filter must fail before making the request.

Test two input items that render differently, an empty list, an unknown
column, repeated names and a partially filled row. Verify that changing
the combination mode changes the returned records.
