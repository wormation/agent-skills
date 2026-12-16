---
name: wormation-plugin-development
description: Create, modify, build and test standalone Wormation WebAssembly nodes in Rust, JavaScript or Python. Use for a new custom Wormation node, node palette placement and categories, plugin credentials, authenticated HTTP calls, OpenTelemetry tracing, plugin-hello-* template projects, WIT guest bindings, item transforms or dynamic output ports. For JavaScript inside one workflow use the Code node instead.
license: MIT
---

# Develop a Wormation node

Work in the local plugin project. Limit changes to source, dependencies,
fixtures and build outputs. For an existing project, read its manifest, guest entry point, SDK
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
cd my-plugin
```

Rename `id`, `kinds`, `display_name`, and (for Rust) `Cargo.toml` package name
before distributing. If your node needs no outbound HTTP calls or credentials,
reset `hosts = []` and `http_credential = false` in `manifest.toml` and remove
the Postman Echo helper.

### GitLab project topic

Every Wormation plugin repository hosted on GitLab should have the
`wormation-plugin` project topic so people can find plugins by topic.
In **Settings → General → Naming, topics, avatar → Topics**, add
`wormation-plugin` if missing, keep existing topics and select **Save changes**.
If you lack access, ask a project maintainer to add it.

## Choose the published SDK

For new guests or a requested upgrade, use the matching package from
[SDK 0.1.1](https://github.com/wormation/plugin-sdk/releases/tag/v0.1.1).
Keep existing pins for unrelated edits. The SDK, host and plugin have
independent versions. Use the installed package's WIT and bindings together.

- **Rust (crates.io):** `cargo add wormation-plugin-sdk@=0.1.1 --features guest`.
  For shared pins, update `[workspace.dependencies]`. Keep `Cargo.lock` in sync.
  Import `wormation_plugin_sdk::guest` and export with `guest::export!`.
- **JavaScript (npm):** `npm install --save-exact @wormation/plugin-sdk@0.1.1`.
  Commit `package-lock.json`. Import guest helpers from `@wormation/plugin-sdk`
  and `witPath` from `@wormation/plugin-sdk/build` in Node only. Keep
  `wormation:*` external when bundling; pass `--wit "$wit" --world-name plugin`
  to jco with `wit` set to `witPath`.
- **Python (PyPI):** `uv add wormation-plugin-sdk==0.1.1` updates `pyproject.toml`
  and `uv.lock`. Import `node, host, types, Err` from `wormation_plugin_sdk.guest`.
  In the build script, `import wormation_plugin_sdk as sdk` and pass
  `sdk.wit_path()` to `componentize-py -d`, `-w plugin` for the world and
  `Path(sdk.__file__).parent.parent` as an extra `componentize -p` search
  path. Keep `stubs/` on the editor path only.

For templates with `sdk-wit.sha256`, compare the installed `node.wit` digest
with `sha256` in the release's `release.json` before changing the pin.
SDK 0.1.0 and 0.1.1 have identical WIT. Rebuild and run the checks below.

## Choose the execution contract

Keep the default `plugin` world for 0.26/0.27 hosts. For item errors, typed
rendering, time, retry opt-out or scoped operations, verify that the packer,
server and workers support `wormation:node@0.3.0` and the cluster has enabled
it. Use SDK 0.2.0 with world `plugin-v3`:

- Rust: feature `guest-v3`, `guest_v3::export_v3!`.
- JavaScript: `@wormation/plugin-sdk/v3`, `witV3Path` from the build module.
- Python: `wormation_plugin_sdk.v3.guest`, `wit_v3_path()` and `v3/stubs`.

Match every descriptor to `protocol = "0.3.0"` and an execution table:

```toml
[execution."acme.create"]
automatic_retry = false
requires = ["expressions", "http", "batch"]
```

For non-idempotent writes, disable retries and treat lost replies as unknown
outcomes. Never resubmit automatically. With `batch`, use one `main` input,
one instance and one preflight across windows of up to 15 items. Empty input
allows one preflight. Budget one further request per item, up to 1,024 items
total. Use `batch.offset + local_index` for rendering and outcome origins.
Stop before the next write on failure unless `collect-item-errors` is set;
then return ordered item failures with their original sources.

Use `clock` for host UTC milliseconds. For `binary-download`, return the
host reference under `binary`; for `binary-upload`, pass the original source
and its `binary.id`. Keep transfers outside batch mode. Use an isolated
`approval` kind to send one notification with `{"$approval":"approve"}` and
`{"$approval":"reject"}` as button IDs. The host owns decisions and callbacks.
Uploads and notifications require `automatic_retry = false`.

## Implement the default guest

1. Pick a namespaced kind such as `acme.normalize`. Avoid `core`, `trigger`,
   `ai`, `vector`, `tenantpkg` and `integration`. Match **all** exported kinds
   in `manifest.toml`. Keep the package ID stable across upgrades. Pure transforms
   need `hosts = []` and `http_credential = false`.
2. Edit `src/lib.rs`, `guest.js` or `guest.py`. Use the SDK's WIT package
   `wormation:node@0.2.0`, world `plugin`. Verify packer and host support.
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

## Place nodes in the palette

Set `category` on each node returned by the guest's `descriptors` function,
not in `manifest.toml`. Replace the template's `Examples` value. A package
can expose nodes in different sections without changing their kinds.

**Put service integrations in `Integrations`**, even when they use HTTP.
For example, set `category: "Integrations".into()` in Rust,
`category: "Integrations"` in JavaScript or `category="Integrations"` in Python.

Use the exact spelling and capitalization below. Other labels create separate
sections that follow the built-in categories alphabetically.

| Category | Choose it for | Examples |
| --- | --- | --- |
| `Triggers` | Events that start a workflow | Schedule, incoming webhook |
| `AI` | Model and embedding operations | Classify text, generate embeddings |
| `Flow` | Routing and execution order | Branch, merge, wait |
| `Data` | Transforming or parsing items | Parse CSV, normalize order fields |
| `Network` | Generic protocol operations | Send an HTTP request to any URL |
| `Integrations` | Actions specific to a service | Create a GitLab issue, fetch a Magento order |
| `Utility` | General workflow helpers | Log a message, generate a UUID |

The category controls placement only. Choosing `Triggers` does not make a
guest a trigger. After rebuilding and activating the updated plugin, reload
the editor and check each node in the unfiltered palette.

## Authenticate an API call

Check the target host's manifest reference, not just its WIT version.
For an optional saved HTTP credential shared by all kinds in a tenant package,
set these top-level keys in `manifest.toml`:

```toml
hosts = ["api.acme.example"]
http_credential = true
```

The node's picker lists approved credentials for `https://api.acme.example`.
Call `http-fetch` without an auth header; the host applies the
credential at its exact origin. Keep tokens out of config, fixtures and logs.
The optional picker applies to every kind. Split packages for different grants.

For a dedicated service credential, bind the type to the kinds that need it.
Do not combine this with `http_credential = true`.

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

Only orders receives the picker. Bind multiple
kinds to share a type. Omit `test_path` unless the service offers a read-only
GET with 2xx success. For header auth use `{ kind = "header", name = "X-Api-Key",
value = "api_key" }`. For Basic, reference a public username field and secret
password field, e.g. `{ kind = "basic", username = "user", password = "password" }`.
Declare the referenced auth fields. The worker applies auth; omit `credential`
from the guest schema and authentication headers from `http-fetch`. Include
missing credentials and wrong-origin requests in the user's tenant test plan.

### Connect to self-hosted services

If each installation has its own host (a shop system, self-managed GitLab),
omit `origin` from the credential type and leave `hosts` empty:

- `hosts_from_credentials = true`. Each credential stores a
  *Service URL*, any public HTTPS origin. On each run the plugin may call the
  URL of the credential selected on the node. Nothing to approve per host.
- `tenant_hosts = true`. The administrator lists exact host names
  under Manage capabilities; Service URLs must be on them. Also works with
  `http_credential = true`, e.g. for OAuth 2 client credentials.

Both may be set. A fixed `origin` still needs its exact host in `hosts`, and
`origin` is reserved as a field name. Read the base URL from the selected
connection (next section). An authenticated request to another origin fails.

### Describe a connection

A credential type can hold a whole connection, like a CLI connection profile,
so the node only selects it:

```toml
[[credential_types]]
id = "connection"
label = "Shop connection"
expose = true                      # pass URL and public fields to the guest
test_path = "/api/v1/me"
fields = [
  { name = "token", label = "Access token", secret = true },
  { name = "region", label = "Region", secret = false, default = "eu", options = [
      { value = "eu", label = "Europe" }, { value = "us", label = "United States" } ] },
  { name = "account", label = "Account ID", secret = false, required = false },
]
auth = { kind = "bearer", token = "token" }
```

Up to eight public connection fields may follow the auth fields; `required`
defaults to true, `default` prefills, `options` renders a select. Only auth
fields can be secret. With `expose = true` the guest finds
`config.credential = {"origin": "https://…", "fields": {"region": "eu", …}}`
for the selected credential and builds its URLs from it; secrets, tokens, the
credential ID and name never appear. With `service_url.path`, also read
`config.credential.url`. Without `expose`, `credential` is absent.
Remove duplicate URL or account fields from the node form.

For OAuth services use
`auth = { kind = "oauth2_client_credentials", client_id = "client_id",
client_secret = "client_secret", token_url = "https://auth.example.com/token",
scope = "read" }` with a public `client_id` and secret `client_secret` field.
The token URL must be HTTPS on a host listed in `hosts`; the administrator
approves it with the type. The worker exchanges, stores and refreshes the token
and applies it as Bearer on the credential's origin; the guest never sees it.

A type has one strategy. To offer several connections on one node, for example
a token type and an OAuth type, add one `[[credential_bindings]]` entry per type
for the same kind with the same `required` flag; the guest tells them apart by
`config.credential.type` (the local type ID).

Explain fields with `description` and `placeholder`. For a type without
`origin`, `service_url = { label = "REST endpoint", description = "…",
placeholder = "https://api.example.com/<tenant>", path = true }` renames the
Service URL field; `path = true` accepts a base path such as a tenant ID, and
the guest gets the full address as `config.credential.url` (authentication
still applies to the origin). Use neutral placeholders, never real customer
URLs or IDs. Renaming a field, changing `required`, options, `expose` or the
strategy changes the type's ID; labels, descriptions and placeholders don't.

### Add package and node icons

A tenant package can ship up to eight SVG icons. Add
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

## Trace a plugin (v0.23.0+)

The worker creates `plugin.operation` and HTTP client spans for existing guests.
Use a static `operation` select for meaningful labels. Never put URLs, IDs,
payloads, credentials or raw errors into telemetry. Keep exporters and trace
headers in the host; a guest needs no collector grant.

With Rust SDK 0.1.1 and the `guest` feature, call `guest::telemetry::fallback()` when
switching lookup strategies. Use `batch()` or `once()` for execution mode.
Keep `let _item = guest::telemetry::item();` in the loop body and scope
`let _phase = guest::telemetry::phase(guest::telemetry::Phase::Transform);`
inside the work being timed. Allow one item and one phase at a time; the
host accepts 64 events per execution, including closing events.

For an existing local observability setup, look for `wormation-worker` in
Jaeger at `http://localhost:16686`. The `observability` Compose profile uses
the OTLP endpoint `http://localhost:4317`. Item spans depend on the worker's
`WORMATION_PLUGIN_ITEM_SPANS` setting. Trace propagation is limited to
approved exact origins in `WORMATION_TRACE_ORIGINS`.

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

Report the changed files, kind, component path, checks and limitations.
The development deliverable is the tested `plugin.wasm`. For release artifacts
see `wormation-plugin-packaging` or the [plugin guide](https://docs.wormation.com/wormation/latest/plugins.html).
