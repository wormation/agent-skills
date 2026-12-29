# Test API nodes and check limits

`plugin test` has no network access. `plugin_lab.py` runs the compiled component
with scripted API replies and the execution limits of a Wormation 0.62.0 host. It needs `uv`.
It also simulates the opt-in execution metadata introduced in 0.73.0.
Supply the normalized origin the worker would return, or omit it to
test a missing or invalid public URL. Use a real worker to test URL validation.

## Commands

Projects made with `new` contain a copy. Their `check.py` also packs the plugin and
runs it with `config.json`, so keep every required setting in that file. For others, use the skill's `scripts/` path.

```sh
uv run plugin_lab.py manifest --write   # set kinds, protocol and requires from the component
uv run plugin_lab.py test cases.py      # run the scripted cases
uv run plugin_lab.py test cases.py --only "missing id"
uv run plugin_lab.py inspect            # show the descriptors and form schema
```

`manifest --write` keeps every other setting. Run it after each descriptor change.

## Write cases

A `.py` file sets `cases`; a `.json` file holds the same list:

```python
cases = [{
    "name": "second write fails",
    "items": [{"n": 1}, {"n": 2}],
    "config": {"payload": {"n": "{{ $json.n }}"}},
    "credential": {"origin": "https://api.acme.example"},
    "http": [
        {"method": "POST", "url": "https://api.acme.example/v1/orders",
         "expect_json": {"n": 1}, "status": 201, "json": {"id": 1}},
        {"method": "POST", "expect_json": {"n": 2}, "status": 422},
    ],
    "expect": {"error": {"type": "execution", "contains": "422"}, "requests": 2},
}]
```

| Key | Meaning |
|---|---|
| `items` or `inputs` | Items for `main`, or items by port |
| `kind` | Needed if the component has several kinds |
| `http` | Replies in order. Every one must be requested. `method`, `url`, `expect_json` and `expect_headers` are checked if present |
| Reply | `status` (200), `headers`, `json` or `body`, or `error` for a lost request; `repeat` |
| `credential` | Simulates a saved account: `origin`, optional `header`, and `connection` for exposed fields |
| `continue_on_item_errors` | The user chose to continue on item errors |
| `rendered` | `{"field": [value per item]}` for expressions other than `$json` paths and `$itemIndex` |
| `execution` | Mock metadata, for example `{"adminUiUrl":"https://ui.example","manual":false,"timezone":"Europe/Berlin"}`. Defaults to a null origin, manual run and UTC. |
| `now_ms` | Fixed time for `clock` |
| `expect` | `items` or `output` by port, `origins`, `item_errors`, `error`, `requests`, `suspend` |

Cover these for every API node: a normal reply, two items, 16 or more items, a
failed second item (in both error modes with protocol 0.3.0), missing input, and an invalid setting that
sends nothing. For writes add a lost reply: exactly one request.

## Stay within the limits

| Limit per execution | Value |
|---|---|
| HTTP requests, default protocol or 0.3.0 without `batch` | **16** |
| HTTP requests with `batch` | One per item plus one, at most 1,024 |
| HTTP requests with paged reads | 10 or 100 per item, at most 1,024 |
| Time, all windows together | 30 seconds |
| Memory and total output | 128 MiB and 32 MiB |
| Compute (fuel) | 1 billion units |
| Compute for `descriptors` | 10 million units |

So a default-protocol node that sends one request per item **fails at item 17**.
Use `batch`, or reject larger inputs before the first request.

Fuel is what large reads use up first. Each case prints its share. Measured
with 1.8 KB records and a simple transform:

| Language | Records per execution | Main cost |
|---|---|---|
| Rust | 8,000 at 53% fuel | — |
| Python | About 4,500 | Parsing and encoding JSON |
| JavaScript | Between 100 and 200 | Every byte returned to the host: 375 KB in total |

Choose Rust for lists and bulk reads. In JavaScript return few fields. In Python
call `gc.disable()` at module scope: a collection crashes the node, which
otherwise happens between 250 and 500 such records. Add a case with the largest
expected reply and keep it below 70% fuel.

## Know what stays open

`plugin test` cannot run a kind that requires a credential; the lab can.

The lab does not cover grants, the credential picker, the editor form, redaction,
real TLS, the time limit, file transfers or protected requests. Test
those in a test tenant and report them as open. From Wormation 0.61 a development
link also runs transfers and protected requests, but not the grants.

For service lookups, `manifest` derives one `choices:<key>` per `lookups`
entry. Two keys targeting `sku` need two grants. Validate the routes with
`plugin pack` and a compatible SDK. The lab never performs the worker GET.
Test connection lookups with a saved connection and public lookups without
one. Check denial after revocation and manual fallback in both cases.

For a column mapper, test a saved `columns` array with a gap in its zero-based
positions, a per-item value and a match key. The lab checks the lookup target
and `a1Header` parent and renders the saved values. Use scripted API replies
to test reordered or missing columns before a write. Check OAuth permissions
and actual picker requests separately on a compatible installation.

For scoped routes or bracketed parameters use Wormation 0.67+ throughout.
For four distinct parents use SDK 0.8.0 and Wormation 0.68+ throughout.
On a mixed fleet, check that the host blocks the lookup even when the user
omits an optional fourth input. Verify that manual entry still works.
Test page two, then change the connection, operation or store. Discard stale
results and verify that granting one route leaves the other inaccessible.

To link a project on a trusted development server with links enabled, build it, then
use **Admin settings → Plugins → Development → Linked directories**, or run this with
the server's environment:

```sh
wormation-server plugin link "$(pwd -P)" --tenant default
```

Rebuilding refreshes the node. See [development links](https://docs.wormation.com/wormation/latest/development/local-links.html).
