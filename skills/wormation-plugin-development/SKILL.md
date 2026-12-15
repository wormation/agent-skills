---
name: wormation-plugin-development
description: Create, modify, build and test standalone Wormation WebAssembly nodes in Rust, JavaScript or Python. Use for a new custom Wormation node, plugin credentials, authenticated HTTP calls, plugin-hello-* template projects, WIT guest bindings, item transforms or dynamic output ports. For JavaScript inside one workflow use the Code node instead.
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
2. Edit `src/lib.rs`, `guest.js` or `guest.py`. The current WIT package is
   `wormation:node@0.2.0`, world `plugin`. Match the target host's WIT and SDK:
   older checkouts use `rustmation:node@0.2.0`. When migrating, regenerate
   bindings, update guest imports and use a packer that supports the new namespace.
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

## Authenticate an API call

Check the target host's manifest reference, not just its WIT version.
Wormation 0.15.0 supports a saved HTTP credential for tenant packages.
For example, set these top-level keys in `manifest.toml`:

```toml
hosts = ["api.acme.example"]
http_credential = true
```

After admin approval, select a saved credential for `https://api.acme.example`
on the node. Call `http-fetch` without an auth header; the host applies the
credential at its exact origin. Keep tokens out of config, fixtures and logs.
The optional picker applies to every kind. Split packages for different grants.

For **Wormation v0.17.0+**, use this alternative for a dedicated service
credential. Check the packer, server and workers, since the WIT is unchanged.
Replace the generic grant; do not combine this with `http_credential = true`.

```toml
id = "acme"
version = "1.0.0"
kinds = ["acme.orders", "acme.format"]
hosts = ["api.acme.example"]

[[credential_types]]
id = "account"
label = "Acme API"
origin = "https://api.acme.example"
fields = [{ name = "api_key", label = "Access token", secret = true }]
auth = { kind = "bearer", token = "api_key" }
test_path = "/v1/me"

[[credential_bindings]]
type = "account"
kinds = ["acme.orders"]
required = true
```

Only orders receives the picker. Each kind may have one binding. Bind multiple
kinds to share a type. Omit `test_path` unless the service offers a read-only
GET with 2xx success. For header auth use `{ kind = "header", name = "X-Api-Key",
value = "api_key" }`. For Basic, reference a public username field and secret
password field, e.g. `{ kind = "basic", username = "user", password = "password" }`.
Declare exactly the referenced fields. The worker applies auth; omit `credential`
from the guest schema and authentication headers from `http-fetch`. Test on an
approved tenant, including missing credentials and a wrong-origin request.

### Connect to self-hosted services

If each installation has its own host (a shop system, self-managed GitLab),
omit `origin` from the credential type and leave `hosts` empty:

- **v0.19.0+:** `hosts_from_credentials = true`. Each credential stores a
  *Service URL*, any public HTTPS origin. On each run the plugin may call the
  URL of the credential selected on the node. Nothing to approve per host.
- **v0.18.0+:** `tenant_hosts = true`. The administrator lists exact host names
  under Manage capabilities; Service URLs must be on them. Also works with
  `http_credential = true`, e.g. for OAuth 2 client credentials.

Both may be set. A fixed `origin` still needs its exact host in `hosts`, and
`origin` is reserved as a field name. Read the base URL from node config and
document that it must equal the credential's Service URL: the guest never sees
the credential, and an authenticated request to another origin fails.

### Add package and node icons

On **Wormation v0.20.0+** a tenant package can ship up to eight SVG icons. Add
them to `manifest.toml` and choose the package icon:

```toml
icon = "plugin:acme"        # or a built-in name such as "globe"

[icons]
acme = "assets/acme.svg"    # relative to manifest.toml
```

In `descriptors()`, set a node's `icon` to `plugin:acme` for a package icon or
to a built-in Lucide name or `brand:<name>`. Every `plugin:` name must be
declared under `[icons]`, or packing and installation fail. Icon names are
kebab-case, at most 32 characters.

Draw plain vector shapes only: a root `<svg>` with a `viewBox`, and `g`,
`path`, `circle`, `ellipse`, `rect`, `line`, `polyline` and `polygon`. Colours
are `none`, `currentColor` or hex. `script`, `style`, `image`, `use`, `defs`,
gradients, `text` and `url(…)` reject the package; titles, IDs and editor
metadata are removed. Each icon may have at most 8 KiB of markup. Use
`currentColor` with `fill="none" stroke="currentColor" stroke-width="2"` to
follow the theme, or hex colours to keep a logo's brand colours.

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
