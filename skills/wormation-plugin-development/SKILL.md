---
name: wormation-plugin-development
description: Create, modify, build and test standalone Wormation WebAssembly nodes in Rust, JavaScript or Python. Use for a new custom Wormation node, plugin-hello-* template projects, WIT guest bindings, item transforms or dynamic output ports. For JavaScript inside one workflow use the Code node instead.
license: MIT
---

# Develop a Wormation node

Start with the user's target runtime and project. A plugin adds a reusable node
type. For an existing project, read its manifest, guest entry point, WIT or SDK
pin, build script and fixtures before editing. Preserve local changes. Do not
scaffold over an existing directory.

## Start from a template repository

Use the requested language or the existing project's language. For a new project
without a preference, use Rust. Start from the matching GitHub Template
repository — [plugin-hello-rust](https://github.com/wormation/plugin-hello-rust),
[plugin-hello-javascript](https://github.com/wormation/plugin-hello-javascript),
or [plugin-hello-python](https://github.com/wormation/plugin-hello-python) — via
**Use this template** or `git clone` into a fresh directory. Missing repository
access? Use the
[standalone tutorial](https://docs.wormation.com/wormation/latest/plugin-tutorial.html)
or matching local Wormation examples. Don't assume a monorepo or remote access.

```sh
# Substitute plugin-hello-javascript or plugin-hello-python for JS or Python.
git clone --depth 1 https://github.com/wormation/plugin-hello-rust.git my-plugin
rm -rf my-plugin/.git && cd my-plugin
```

Rename `id`, `kinds`, `display_name`, and (for Rust) `Cargo.toml` package name
before distributing. If your node needs no outbound HTTP calls or credentials,
reset `hosts = []` and `http_credential = false` in `manifest.toml` and remove
the Postman Echo helper.

## Implement the guest

1. Pick a namespaced kind such as `acme.normalize`. Avoid `core`, `trigger`,
   `ai`, `vector`, `tenantpkg` and `integration`. Match **all** exported kinds
   in `manifest.toml`. Keep the package ID stable across upgrades. Pure transforms
   need `hosts = []` and `http_credential = false`.
2. Edit `src/lib.rs`, `guest.js` or `guest.py`. For Wormation 0.15.0 the WIT
   package is `rustmation:node@0.2.0`, world `plugin`. Keep the historical
   package name. Verify other versions against their actual bindings.
3. Implement `descriptors`, `output-ports` and `execute` using the language
   bindings. Return a JSON **string** containing `fields` for `config-schema`.
   Set guest defaults even when the editor also supplies them. Reject invalid
   settings as configuration errors. For conditional controls see
   `wormation-plugin-forms` if installed.
4. Read `context.inputs` by port. Each `items` string encodes an array of objects.
   Preserve unrelated fields and item order unless the task says otherwise.
   Return arrays of objects on declared ports. For dynamic outputs set the
   descriptor flag and ensure port discovery and execution agree for every config.
5. Instances are fresh per execution. Use only declared host imports (logging
   and HTTP); no direct WASI filesystem, process, network or secret access.

## Verify the requested behavior

Replace greeting-specific expectations in `check.py`, `items.json`, `config.json`
and `expected.json` when changing the transform. Include multiple items, omitted
config, an override and an invalid value. Check actual output by port.

```sh
sh build.sh
python3 check.py
```

Use `wormation-server` on PATH or set `WORMATION_SERVER` to an absolute path.
Rust requires `wasm32-unknown-unknown` and `wasm-tools component new` after
building the cdylib. JS uses jco with `--disable all`; Python uses
componentize-py with `--stub-wasi`. The template `build.sh` scripts supply the flags.
Use `plugin.wasm`, not the Rust core module.

Report the changed files, kind, component path, checks and limitations. The
template `check.py` script uses a temporary package; create a persistent bundle only when
requested. See the [plugin guide](https://docs.wormation.com/wormation/latest/plugins.html).
