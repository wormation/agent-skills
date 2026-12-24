# HTTP requests and response items

How to call an API and turn its reply into workflow items. Applies to both
protocols unless a section names 0.3.0.

## Map responses to items

Follow **HTTP Request v2** for new HTTP-backed operations. In both WIT worlds
`http-fetch` returns status, headers and body bytes to the guest. The guest
checks for HTTP and service errors, parses the response and emits the data
directly. Keep credential redaction and error handling in effect in both modes.
An order ID should be available as `{{ $json.id }}` without a `body` wrapper.

| Parsed response | Default `main` items |
|---|---|
| `{"id":7,"body":"note","lines":[1,2]}` | `[{"id":7,"body":"note","lines":[1,2]}]` |
| `[{"id":1},2,null,[3]]` | `[{"id":1},{"value":2},{"value":null},{"value":[3]}]` |
| `[]` | `[]` |
| `null` | `[{}]` |
| `false` | `[{"value":false}]` |
| `"ok"` | `[{"value":"ok"}]` |

Split only a top-level array, once. Keep objects intact, including service
fields named `body`, `status` or `headers`. Wrap scalars and every non-object
array element in `value`. Preserve input, page and element order, including
duplicates. Bound page counts, bytes and emitted items. For `plugin`, encode
the array per port. For `plugin-v3`, emit one outcome per object with the
request's source port and original index on every row (including batch offset).

If users need HTTP metadata, offer **Raw data (full response)** as a static
boolean `useRawData`. Default to `false` in the form and when omitted in
`execute`; reject non-booleans. When enabled, emit one `{status, headers, body}`
per successful input, keeping arrays intact. For combined pages use the first
page's metadata. Keep binary downloads as host references with their metadata.

Test the table with scripted replies in `plugin_lab.py`, plus full mode, two inputs
and an error. Verify live calls in a test tenant.
Treat changing a shipped default as a breaking package upgrade. Preserve
pinned versions and document how to update downstream expressions and counts.

## Send requests

- Without `batch` an execution can send only **16 requests**. For one request per
  item use protocol 0.3.0 with `batch`.
- With a credential, replies must be UTF-8 text and an `authorization` header is
  rejected.
- Request exact HTTPS hosts in `hosts`. An unlisted host is denied. Redirects
  are not followed and private addresses are blocked by default.
- Leave authentication headers out. The host applies the selected credential.
- The request and response bodies are limited to 2 MiB each. In protocol 0.3.0
  set `max-response-bytes` and `timeout-ms`; host limits always win.
- Check the status before parsing. Report the status, plus a known
  service error code if useful, never raw bodies, URLs with secrets or credentials.

## Read several pages (protocol 0.3.0)

With `batch` and `http` alone, each item gets one request plus the shared
preflight. For pagination opt in:

| Need | Schema | Extra manifest requirements | Bodyless GETs per item |
|---|---|---|---|
| Up to 10 pages | `pagedReads: true` | `paged-reads` | 10 |
| Up to 100 pages | also `pageLimit: 100` | `paged-reads`, `extended-pages` | 100 |

Both keys go next to `fields`, for example
`schema({ pagedReads: true, pageLimit: 100, fields: [...] })`.

The first request selects the mode for the whole invocation. Mixing paged reads
with writes is rejected, and paged mode has no extra preflight. The total stays
at 1,024 requests. Check the worst case against `batch.total` before the first
request. Example for 30 pages per item, at most 34 items:

```toml
[execution."acme.orders"]
automatic_retry = true
requires = ["batch", "http", "paged-reads", "extended-pages"]
```

## Handle larger bodies (protocol 0.3.0)

Set `httpBodyMiB: 10` in the schema and add `http-body-10m` next to `batch` and
`http` to raise both body limits to 10 MiB. No other value is accepted. Also set
the request's `max-response-bytes`. Memory, output and deadline budgets still
apply. For larger or binary content use a file transfer.

[Limits](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#limits-and-capabilities) ·
[Batched reads](https://docs.wormation.com/wormation/latest/development/plugin-auth.html)
