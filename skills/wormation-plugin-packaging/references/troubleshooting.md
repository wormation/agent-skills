# Troubleshooting by stage

Find the first stage that fails, starting with the build. Applies to all
supported versions.

## Build and link

| Symptom | Likely cause | Next check |
|---|---|---|
| Unknown import `wormation:node/host@…` | Component and CLI use different protocols | `wasm-tools component wit plugin.wasm`, then the CLI, CI verifier, server and worker versions |
| Load fails on a WASI import | Missing `--disable all`, `--stub-wasi` or component conversion | Build flags |
| `fields[2].default` or `requires_provider` error | A form or credential helper rejected its input | Follow the path back to the build input |
| Fuel exhausted in `descriptors()` | The schema is rebuilt on every call | Serialize it at module scope; validate large Rust forms in a native test |

## Pack

| Symptom | Likely cause | Next check |
|---|---|---|
| Execution policy mismatch | Manifest `requires` differs from descriptor and schema | The requirements reference |
| Unknown manifest field or requirement | The packer is older than the feature | Packer version and the CI pin |
| Icon rejected | Unsupported SVG element or name missing from `[icons]` | The element named in the error |
| Output file exists | `pack` never overwrites | Use a new filename |

## Upload

| Symptom | Likely cause | Next check |
|---|---|---|
| Invalid JSON | A `.wasm` file was uploaded or renamed | Pack a `.wormation-plugin` bundle |
| Signature rejected | Unsigned bundle, wrong key or changed content | Signature policy; sign again after any change |
| Version already exists | Package versions are immutable | Bump the version |
| Component too large | Over 24 MiB | Reduce dependencies and strip the build |
| Protocol inactive | The installation has not activated 0.3.0 | Operator: **Workers → Update protocol** |

## Editor

| Symptom | Likely cause | Next check |
|---|---|---|
| Node missing from the palette | Wrong tenant, not enabled or stale editor | Activation, then reload |
| Node in the wrong section | `category` in the descriptor | Service integrations belong in `Integrations` |
| Credential picker missing | Kind is not bound, or grant missing | Pinned version, bindings and approvals |
| Development link rejected | The host predates the capability, 0.61 for most of them, or the provider contract differs from the pin | Server version, then the capability or digest named in the error |
| `Development build changed` | The project was rebuilt or unlinked during the run | Start a new run; check the service before repeating a write |

## Run

| Symptom | Likely cause | Next check |
|---|---|---|
| Host denied | Destination not approved | Exact host and port under **Manage capabilities** |
| Authenticated call fails | Request origin differs from the credential's | Scheme, host, port and Service URL |
| Private address blocked | Default network policy | Installation administrator: **Network access** |
| Response too large | 2 MiB limit | Smaller pages, or `http-body-10m` with protocol 0.3.0 |
| Request budget exhausted | One request per item in a batch | `paged-reads` or `extended-pages` |
| Works on one worker only | Mixed versions or directory contents | Worker versions, components and limits |
| Write outcome unknown | Reply was lost | Check the service. Never resend automatically |

## Check account changes

Changing a Service URL requires re-entering secrets in the same save.
Without approval for the OAuth token URL's host, the type
stays unavailable and the worker never contacts the token URL. A failed token
exchange shows as a connection-test or execution error naming the token request.

Report versions, the failing stage, actual output and what remains unverified.

[Limits](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#limits-and-capabilities)
