# File transfers

Download and upload run-local files with protocol 0.3.0. The guest handles
references, never file bytes. Transfers need an installed package or, from
Wormation 0.61, a development link. `plugin test` and `plugin_lab.py` cannot run them.

## Common rules

- Use a separate kind without `batch`. Each operation needs its own grant in an installed package.
- The input or output item carries `binary: {"id": …, "size": …}`.
- Keep the original `main` source port and index.

## Download

Declare `binary-download`. Call `download` with a GET and a positive
`max-response-bytes` (64 MiB in total). Return the reference under `binary` on
an output item, or the host discards the file.

To check the HTTP status or headers, set `downloadEnvelope: true` in the schema
and require `download-envelope`. `download` then returns
`{status, headers, binary: {id, size}}`. The host rejects partial replies.

## Upload

Declare `binary-upload` and `automatic_retry = false`. Call `upload` with a POST
without a body or framing headers, the original `main` source, its `binary.id`
and JSON metadata. The worker sets boundary and length.

| Body | Metadata | Schema and extra requirement |
|---|---|---|
| Multipart/related, e.g. Google Drive | `{"mediaType":"text/plain","metadata":{"name":"notes.txt"}}` | None |
| One named form file (0.53+) | `{"format":"form-data","field":"attachment","filename":"Résumé.txt","mediaType":"text/plain"}` | `uploadFormats: ["form-data"]`, `binary-upload-form-data` |
| File bytes only (0.53+) | `{"format":"raw","mediaType":"application/octet-stream"}` | `uploadFormats: ["raw"]`, `binary-upload-raw` |

List only the formats you use, in both places:

```toml
[execution."acme.attach"]
automatic_retry = false
requires = ["binary-upload", "binary-upload-form-data"]
```

- `field`: 1–64 ASCII letters, digits, `_` or `-`.
- `filename`: a UTF-8 basename up to 255 bytes without separators or quotes.
- Limits: 5,000,000 bytes per file, 64 KiB per reply, 16 calls per execution.

**After a lost reply, check the service for the file.** Never upload again
automatically.

[Operator review](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#_review_file_transfers_and_notifications)
