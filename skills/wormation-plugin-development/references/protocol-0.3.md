# Protocol 0.3.0 execution

Rules for the `plugin-v3` world: per-item rendering, batches, item errors, time
and retry control. Requires Wormation 0.28 or later with the protocol activated.

## Opt in

The world exports `wormation:node/node@0.3.0`. Verify support in the packer, CI
verifier, server and all workers. An operator activates the protocol under
**Workers**; packing or linking never activates it. Use the matching entry points:

- Rust: feature `guest-v3`, `use wormation_plugin_sdk::guest_v3;` and
  `guest_v3::export_v3!(MyNode with_types_in guest_v3)`.
- JavaScript: `@wormation/plugin-sdk/v3`, `witV3Path` from the build module
  and `--world-name plugin-v3`.
- Python: `wormation_plugin_sdk.v3.guest`, `wit_v3_path()`, `-w plugin-v3`
  and `v3/stubs` for the editor.

Set the top-level protocol and match each exported kind's execution table to
its descriptor (`automatic-retry` and `requires`):

```toml
protocol = "0.3.0"

[execution."acme.create"]
automatic_retry = false
requires = ["expressions", "http", "batch"]
```

`plugin_lab.py manifest --write` derives this table from the component.

Schema properties such as `pagedReads` add further manifest requirements. Leave
those out of the descriptor's `requires`, which only knows `clock`,
`expressions`, `http`, `batch`, `binary-download` and `binary-upload` on current hosts.

## Return outcomes

Return one outcome per item with its source `port` and original `index`. Items
are encoded as JSON strings. The starters show this in every language. In JavaScript:

```js
return { tag: "output", val: [{ tag: "item", val: {
  port: "main", item: JSON.stringify({ id: 7 }), origin: { port: "main", index: 0 },
} }] };
```

Execution stops at the first failure unless `collect-item-errors` is set.
Then return ordered item failures (`tag: "failure"`) with their original sources.

## Work in batches

- Declare one `main` input. The host calls `execute` on the same instance with
  windows of up to 15 items. All windows share one deadline, fuel and output budget.
- `batch.offset` is the original index of the first item and `batch.total` the
  size of the whole input. Use `batch.offset + local_index` for rendering and
  outcome origins.
- Run a preflight only at offset 0 and keep its result in instance memory.
  Empty input allows one preflight and no item requests.
- Budget one further request per item. The host rejects more than 1,024 items.
- Batches cannot contain file transfers.

## Render expressions

Declare `expressions`. Call `render(field, source)` with a declared field name
and the original source. Decode the returned JSON once. Sources outside the
current window are rejected. Never evaluate expression strings in the guest.

For links back to Wormation on 0.73.0+, set `executionMetadata: true`
in the schema, declare `expressions` and add `execution-metadata` to manifest
requirements. `render("$execution", source)` returns JSON with `adminUiUrl`
(public origin or null), `manual` and `timezone`. Use the run ID from context.
Stop before sending if the address is missing. In the lab, supply a case with
`"execution":{"adminUiUrl":"https://wormation.example"}`; also test omission.

For fresh random values in a batch, set `randomHex: true` in the schema and
require `random-hex`. Call `render("$randomHex", source)` once per input. The
result contains two compact random v4 UUIDs. Keep generated passwords out of
outputs, logs and errors.

## Write safely

For non-idempotent writes set `automatic_retry = false` and treat lost replies
as unknown outcomes. Never resubmit automatically. Check the service first.
Stop before the next write on failure unless `collect-item-errors` is set.

## Read the time

Declare `clock` and call `now-ms` (`nowMs()` in JavaScript) for host UTC
milliseconds.

[Manifest reference](https://docs.wormation.com/wormation/latest/development/manifest.html)
