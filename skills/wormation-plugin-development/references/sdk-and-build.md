# SDK setup and builds

Pins, imports and build flags per language. Applies to SDK 0.13.0, the current
release. Feature minimums are named where they are lower.

## Choose the version

SDK, protocol, plugin and host versions are independent. **Upgrading the SDK
alone keeps the current protocol**: both WIT worlds are unchanged since
SDK 0.2.0. Forms need SDK 0.3.0; searchable choices, dependent choices and
built-in lookup profiles need 0.4.0 for their helpers. Rust's `forms::CallbackTrigger`
arrived in 0.5.0. SDK 0.6.0 adds service-specific lookup helpers in all three languages.
SDK 0.7.0 supports scoped routes and bracketed parameters. These require
Wormation 0.67.0+ on the packer, CI verifier, server, editor and workers.
SDK 0.8.0 raises the lookup limit to four distinct earlier fields. A fourth
field requires Wormation 0.68.0+ throughout that same toolchain and fleet.
SDK 0.9.0 accepts `token_path` in the connection helpers (Wormation 0.70.0+).
SDK 0.10.0 validates public GET lookups (Wormation 0.71.0+).
SDK 0.11.0 reads execution metadata on Wormation 0.73.0+.
SDK 0.12.0 validates column mapping lookups and `a1Header` (Wormation 0.77.0+).
SDK 0.13.0 adds `oauth1` connections and lookups shared by several connection
types (Wormation 0.78.0+).
Call Rust `guest_v3::execution_metadata(&origin)`, JavaScript `executionMetadata(origin)`
from `@wormation/plugin-sdk/v3/metadata` or Python `execution_metadata(origin)`
from `wormation_plugin_sdk.v3.metadata`.
Check the existing guest imports, build flags and manifest first.
Preserve the world on an SDK upgrade and the SDK pin on unrelated edits. Honor
an explicitly requested older SDK; use hand-written fields before 0.3.0.

## Pin and import

These commands target the default world:

- **Rust (crates.io):** `cargo add wormation-plugin-sdk@=0.13.0 --features guest,forms`.
  `forms` is optional. For an existing `guest-v3` dependency keep `guest-v3`
  and add `forms` to its feature list. Keep `serde_json` as a direct
  dependency when using `json!`.
  For shared pins, update `[workspace.dependencies]`. Keep `Cargo.lock` in sync.
  Import `wormation_plugin_sdk::guest` and export with `guest::export!`.
- **JavaScript (npm):** `npm install --save-exact @wormation/plugin-sdk@0.13.0`.
  Commit `package-lock.json`. Import guest helpers from `@wormation/plugin-sdk`
  and `witPath` from `@wormation/plugin-sdk/build` in Node only. Keep
  `wormation:*` external when bundling; pass `--wit "$wit" --world-name plugin --disable all`
  to jco with `wit` set to `witPath`.
- **Python (PyPI):** `uv add wormation-plugin-sdk==0.13.0` updates `pyproject.toml`
  and `uv.lock`. Import `node, host, types, Err` from `wormation_plugin_sdk.guest`.
  In the build script, `import wormation_plugin_sdk as sdk` and pass
  `sdk.wit_path()` to `componentize-py -d`, `-w plugin` for the world and
  `Path(sdk.__file__).parent.parent` as an extra `componentize -p` search
  path. Include `--stub-wasi`. Keep `stubs/` on the editor path only.

| | `plugin` (default) | `plugin-v3` |
|---|---|---|
| Rust feature | `guest` | `guest-v3` |
| Rust import and export | `guest`, `guest::export!` | `guest_v3`, `guest_v3::export_v3!` |
| JavaScript import | `@wormation/plugin-sdk` | `@wormation/plugin-sdk/v3` |
| JavaScript WIT path | `witPath` | `witV3Path` |
| Python import | `wormation_plugin_sdk.guest` | `wormation_plugin_sdk.v3.guest` |
| Python WIT path | `wit_path()` | `wit_v3_path()` |
| World flag | `plugin` | `plugin-v3` |

When moving a template to `plugin-v3`, also replace the hash in `sdk-wit.sha256`
with `extensions["wit-v3"].sha256` from the SDK's release manifest.

Name the guest feature, the WIT path helper and the world for each language in
upgrade instructions, also for older releases: `guest` for Rust, `witPath` from
`@wormation/plugin-sdk/build` for JavaScript, and `wit_path()` plus the installed
package's parent directory for Python.

## Use the forms module

The same module works with either world:

| Language | Node descriptor | Build-time manifest helpers |
|---|---|---|
| Rust | `use wormation_plugin_sdk::forms::{self, Field, schema};` then `.render()` each field | `forms::connection(&spec)?`, `forms::provider(&spec)?`; a native build script can enable `forms` alone in `[build-dependencies]` |
| JavaScript | `import * as f from "@wormation/plugin-sdk/forms"` | `f.connection(spec)`, `f.provider(spec)` |
| Python | `from wormation_plugin_sdk import forms as f` | `f.connection(spec)`, `f.provider(spec)` |

Serialize static schemas once at module scope in JavaScript and Python.
Validate large Rust catalogues in a native test to conserve WASM fuel.

For a public picker on `plugin-v3`, use the lookup helpers below. Set
`publicHost` to a fixed manifest host. Each route needs `choices:<field>`
and Wormation 0.71.0+ on the host, editor, workers and release tools.
On SDK 0.9.0, write the form as raw JSON and validate it with the packer.

For a connection picker on `plugin-v3`, pass the form, route key and read-only GET
declaration to `forms::with_lookup` (Rust), `f.withLookup` (JavaScript) or
`f.with_lookup` (Python). Pass the returned form into the next call. Declare
`http` in the guest and include `http` and each `choices:<key>` in the manifest.

- **Wormation 0.62+:** use the editable string field's name as the key.
- **Wormation 0.67+:** for [scoped routes](https://github.com/wormation/plugin-sdk/blob/v0.7.0/fixtures/declared-lookups.json),
  give each alternative a unique key. Set `target` to the string field,
  `connection` to a bound credential type ID (or a list, 0.78+) and `when` to allowed values of
  preceding selects. Ensure only one route can match. Bracketed query names
  also require 0.67+, even on a single field-keyed route.

Keep the picker out of default-world builds. An SDK-only upgrade preserves
their existing host compatibility.

## Build

- **Rust:** build the cdylib for `wasm32-unknown-unknown`, then run
  `wasm-tools component new <cdylib>.wasm -o plugin.wasm`.
- **JavaScript:** bundle with esbuild, then `jco componentize ... --disable all`.
- **Python:** `componentize-py ... --stub-wasi`. The stub removes system
  randomness. Never generate secrets in the guest. It also stubs the clock that
  garbage collection reads, so call `gc.disable()` at module scope or large inputs
  crash the node.

The template `build.sh` scripts supply these flags. The host links no WASI
services, so a guest that imports WASI fails to load.

## Check the contract

Use the installed WIT and bindings together. Compare `node.wit` with the
matching release's [release.json](https://github.com/wormation/plugin-sdk/releases/download/v0.13.0/release.json):
`sha256` for `wit/`, `extensions["wit-v3"].sha256` for `wit-v3/`.
An upgrade from 0.2.0 or later needs no change to a matching `sdk-wit.sha256`
or `clock-wit.sha256`. Rebuild from the lockfile, run `python3 check.py`
where provided and check `wasm-tools component wit plugin.wasm`.

If linking fails, compare the export with the intended world: `node@0.2.0`
for `plugin`, `node@0.3.0` for `plugin-v3`. Fix the import, feature or world
flag. Editing the manifest cannot change the component.

[SDK reference](https://docs.wormation.com/wormation/latest/development/sdk.html)
