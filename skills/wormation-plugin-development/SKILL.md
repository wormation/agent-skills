---
name: wormation-plugin-development
description: Create, modify, build and test standalone Wormation WebAssembly nodes in Rust, JavaScript or Python. Use for Wormation Plugin SDK upgrades, SDK versus protocol compatibility, WIT guest bindings, plugin-hello-* templates, palette placement, credentials, authenticated HTTP, mapping API responses to items, tracing, item transforms, paged reads, file transfers, callback triggers and dynamic output ports. For JavaScript inside one workflow use the Code node instead.
license: MIT
---

# Develop a Wormation node

Work in the local plugin project. Limit changes to source, dependencies,
fixtures and build outputs. For an existing project, read its manifest, guest entry point, SDK
pin, build script and fixtures before editing. Preserve local changes. Do not
scaffold over an existing directory.

## Open references when needed

Read a file only when its condition applies. A plain transform needs none. For
guest code, read the starter in your language first: `assets/starters/`.

| Read | When |
|---|---|
| [testing.md](references/testing.md) | Testing any node that calls an API, or handling more than 16 items or large replies |
| [sdk-and-build.md](references/sdk-and-build.md) | Upgrading any SDK version, setting up a build by hand, or fixing a build or link error |
| [protocol-0.3.md](references/protocol-0.3.md) | The node needs per-item expressions, batches, item errors, time or retry control |
| [requirements.md](references/requirements.md) | Writing or checking `requires` in a protocol 0.3.0 manifest, including `choices:<key>` for each service lookup route |
| [http-and-items.md](references/http-and-items.md) | Calling an API, paging, or bodies over 2 MiB |
| [credentials.md](references/credentials.md) | The node needs an account, OAuth client credentials or a configurable destination |
| [oauth1.md](references/oauth1.md) | A service signs requests with OAuth 1.0a, such as a Magento integration |
| [oauth-permissions.md](references/oauth-permissions.md) | Users authorize a plugin or shared account, choose OAuth access levels or look up IDs with their consent |
| [file-transfers.md](references/file-transfers.md) | Uploading or downloading files |
| [protected-and-interactive.md](references/protected-and-interactive.md) | Sending stored secrets, receiving issued tokens or linking to an approval |
| [callback-triggers.md](references/callback-triggers.md) | An external service should start a flow |
| [palette-and-icons.md](references/palette-and-icons.md) | Choosing a category, adding an icon or a repository topic |
| [telemetry.md](references/telemetry.md) | Tracing a plugin |

## Always follow

- **Never put secrets in node settings, fixtures or logs**, including masked or
  hidden fields. The host stores credentials and applies authentication.
- **Never resend a write automatically after a lost reply.** Its outcome is
  unknown. Check the service first.
- **Put the credential picker before all configuration fields.** The host adds
  it for bound kinds. Leave `credential` out of the guest's `fields`.
- **Keep public ID lookups credential-free.** On Wormation 0.71.0+ use
  `publicHost` and `choices:<field>` on an unbound kind. A picker alone
  needs no workflow `http` capability. Keep manual IDs and expressions usable.
- **Check versions everywhere the package is read:** local CLI, CI packer, CI
  verifier, server and all workers. Each must support every feature used.
- **Keep installed versions available to pinned flows.** Never reuse a version.

## Start a project

**API integration:** create a starter. It already has batching, per-item
expressions, item errors, response mapping and ten scripted API tests. Requires `uv`.

```sh
uv run <this skill>/scripts/plugin_lab.py new my-plugin --language rust \
  --id acme-shop --kind acme.orders --host api.acme.com
cd my-plugin && sh build.sh && python3 check.py
```

Get this green before changing anything. Then edit `src/lib.rs`, `guest.js` or
`guest.py`, `cases.py` and `config.json` together. The starter uses protocol 0.3.0.

**Offline transform, or a host without protocol 0.3.0:** clone the template
[plugin-hello-rust](https://github.com/wormation/plugin-hello-rust),
[plugin-hello-javascript](https://github.com/wormation/plugin-hello-javascript) or
[plugin-hello-python](https://github.com/wormation/plugin-hello-python). It
includes CI and release workflows. Rename `id`, `kinds`, `display_name` and the
Cargo package, replace the greeting checks in `check.py`, set your own Git remote
and update the SDK to 0.13.0. Its `check.py`, `README.md`, `justfile` and assets
describe the greeting demo; adapt or remove them. For an API call without protocol
0.3.0, also copy `scripts/plugin_lab.py`, script its replies and reject more than
16 requests before sending the first. Without repository access use the
[standalone tutorial](https://docs.wormation.com/wormation/latest/plugin-tutorial.html).

**Language:** use the requested or existing one, otherwise Rust. JavaScript can
return only about 375 KB per execution, so warn the user before building a list or
bulk node with it.

## Choose the execution contract

| World | Export | Manifest | Use it for |
|---|---|---|---|
| `plugin` (default) | `wormation:node/node@0.2.0` | Omit `protocol` and `execution` | Transforms and up to 16 requests per execution, Wormation 0.26+ |
| `plugin-v3` | `wormation:node/node@0.3.0` | `protocol = "0.3.0"` and one `[execution."<kind>"]` table per kind | One request per item, expressions, item errors and all newer features, 0.28+ with the protocol activated |

Preserve the world of an existing plugin. An SDK upgrade alone does not change
it, and neither does adding `forms`.

## Implement the guest

1. Pick a namespaced kind such as `acme.normalize`. Avoid `core`, `trigger`,
   `ai`, `vector`, `tenantpkg` and `integration`. Match **all** exported kinds
   in `manifest.toml`. Keep the package ID stable across upgrades. Pure transforms
   need `hosts = []` and `http_credential = false`.
2. Edit `src/lib.rs`, `guest.js` or `guest.py`. Use the
   bindings of the chosen world. Verify packer and host support.
3. Implement `descriptors`, `output-ports` and `execute` using the language
   bindings. Return a JSON **string** containing `fields` for `config-schema`.
   Set guest defaults even when the editor also supplies them. Reject invalid
   settings as configuration errors. For conditional controls see
   `wormation-plugin-forms` if installed.
4. Read `context.inputs` by port. Each `items` string encodes an array of objects.
   Process every input in order. For transforms, preserve unrelated fields.
   For HTTP integrations, [map responses to items](#return-http-responses-as-items).
   Return arrays of objects on declared ports. For dynamic outputs set the
   descriptor flag and ensure port discovery and execution agree for every config.
5. Instances are fresh per execution. Use only declared host imports; no direct WASI filesystem, process, network or secret access.

## Return HTTP responses as items

Emit API data directly, as **HTTP Request v2** does, so the next node can read
`{{ $json.id }}`. An object is one item. A top-level array is split once, one
item per element, with scalars wrapped as `{"value": …}`. `[]` emits no items
and `null` emits `{}`. Preserve service fields named `body`, `status` or
`headers`. Offer the `{status, headers, body}` envelope only as an explicit
**Raw data (full response)** option, off by default. Changing a shipped default
is a breaking package upgrade. See the HTTP reference for the full table.

## Place nodes in the palette

Set `category` in `descriptors`, not in `manifest.toml`. Put service integrations
in `Integrations`, item transforms in `Data` and generic protocols in `Network`.

## Verify the requested behavior

Include multiple items, omitted config, an override and an invalid value. Check
actual output by port. For API calls, script the replies in `cases.py` and set the
manifest from the component:

```sh
sh build.sh
uv run plugin_lab.py manifest --write
python3 check.py
```

Use `wormation-server` on PATH or set `WORMATION_SERVER` to an absolute path.
Use the resulting component `plugin.wasm`. `plugin test` alone has no
HTTP or credentials. Report live calls, grants and the editor form as open checks
for a test tenant.

Report the changed files, kind, component path, checks and limitations.
The development deliverable is the tested `plugin.wasm`. For release artifacts
see `wormation-plugin-packaging` or the [plugin guide](https://docs.wormation.com/wormation/latest/plugins.html).
