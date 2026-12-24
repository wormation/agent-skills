# The same form in Rust, JavaScript and Python

A complete List/Create form for SDK 0.3.0 and later. All three versions produce
equal JSON.

## Know what it shows

These examples produce equivalent JSON. With a bound account the editor
starts with **Connection → Operation → Project**. The guest fields start
with Operation because the host supplies Connection. **Create** requires a
request body. **List** ignores a retained body and shows Offset only when Return all
pages is off. `paging` adds an `operation` condition to the supplied fields;
the guest implements pagination and limits.

The examples mark query rows for per-item rendering. For the default
`plugin` world or a guest without the `expressions` capability, omit the
`templates` wrapper or `.templates()` call and keep the query field.

## JavaScript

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

## Python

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

## Rust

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
