---
name: wormation-plugin-packaging
description: Package, sign, install, upgrade or troubleshoot Wormation plugins. Use for .wormation-plugin or legacy .rmplugin bundles, plugin pack and test, manifest mismatches, failed uploads, missing nodes, capability grants and directory deployment.
license: MIT
---

# Ship a Wormation plugin

Start from the supplied source, component or package. Confirm the target
runtime and installation scope. Use the user's `wormation-server` binary
or `WORMATION_SERVER` absolute path. Local CLI checks need no database.
Only install, enable, sign or change grants when requested.

## Build a tenant package

If source changed, run the project's build and tests first. The standalone
Hello World templates (`plugin-hello-*`) use `sh build.sh` and `python3 check.py`;
the latter discards its temporary bundle. Inspect `manifest.toml` or the JSON manifest: stable ID,
semantic version, exact set of exported `kinds`, and least privileges.
Use a new filename; `pack` refuses to overwrite a file.

```sh
cli="${WORMATION_SERVER:-wormation-server}"
"$cli" plugin test plugin.wasm --items items.json --config config.json
"$cli" plugin pack --manifest manifest.toml --component plugin.wasm \
  --output my-plugin-1.0.0.wormation-plugin
"$cli" plugin test my-plugin-1.0.0.wormation-plugin --items items.json --config config.json
```

Substitute actual paths and versions. Omit `--config` for defaults. For
multi-node components supply `--kind acme.format` with the unqualified guest
kind. Compare outputs by port with expected arrays, not just exit status.
Test invalid settings. The CLI supplies `main` only, without credentials or
HTTP grants. It does not check the upload signature or manifest/export match.

If signing is required, append `--signing-key /path/to/seed` to `pack`.
Use an existing protected file containing a hex Ed25519 seed paired with the
server's trusted public key. Never print or commit the seed or ask for it in
chat. Changing the component or manifest requires signing again.

## Choose the installation path

- **One tenant:** Upload the `.wormation-plugin` JSON bundle (manifest plus
  base64 component) under **Admin settings → Plugins → Upload package**.
  Renaming a `.wasm` does not package it. Existing `.rmplugin` bundles also
  work. Open **Manage capabilities** and enable the version. Approve only
  requested exact HTTPS hostnames. HTTP credentials also require a requested
  host and explicit permission. Private networks are blocked for tenant packages.
- **All tenants:** Put the `.wasm` component in `WORMATION_PLUGIN_DIR` on
  the server and every worker and restart those processes. No package is needed.
- **Upgrade:** Bump the manifest version, rebuild, test and upload. Saved nodes
  pin the version and component digest. Replace the node in a draft, restore
  configuration and connections and test before publishing. Keep the old version
  enabled while flows or runs depend on it.

## Check credential compatibility

On 0.15.0 use `http_credential = true` with at least one exact hostname
in `hosts`. The grant covers every kind in the tenant package version.
Directory loading has no saved credential grant. For a missing picker,
check the pinned version and its approvals. For a failed call, compare
the request's scheme, hostname and port with the credential's exact origin.
Verify with a dummy credential in an authorized test tenant.

If `credential_types` or `credential_bindings` fails as an unknown field,
check the packer and deployment versions. These keys require v0.17.0+;
0.15.0 and 0.16.0 reject them. Don't silently replace a required per-kind binding
with optional package-wide access. Explain the difference before repacking.

On v0.17.0+, check that every type has a binding, each kind appears at most
once, and `http_credential` is false or omitted. Upgrade all servers and
workers before activation. At least one worker must be live and all must
report support. Under **Manage capabilities** check the fields, strategy,
destination, test path and affected nodes. Approve both the exact host and
each needed type separately. Test via the node's inline credential editor
if a test path is declared. For an upgrade, existing selections remain pinned to
the old version. On v0.21.0+ an administrator can reuse compatible credentials
under **Manage capabilities → Reuse existing credentials** instead of creating
new ones; a changed field, strategy, destination policy or test path makes a
credential incompatible. Then switch the node to the new version in a draft.
Remove dependent credentials before uninstalling a retired version.

`tenant_hosts` needs v0.18.0+ and `hosts_from_credentials` v0.19.0+; older
packers reject them as unknown fields. With `hosts_from_credentials`, approve
only the type: there is no host to approve, and a credential's Service URL may
be any public HTTPS origin. With `tenant_hosts`, add the exact host names under
Manage capabilities before approving the type. For a failed authenticated call,
compare the node's base URL with the credential's Service URL. Private
networks stay blocked for tenant packages in every mode.

Connection fields (`required`, `default`, `options`, `description`,
`placeholder`), `expose`, `service_url`, several bindings per kind and the
`oauth2_client_credentials` strategy need v0.22.0+; older packers reject them
as unknown fields or duplicate bindings. Users can change a credential's
Service URL only by entering its secrets again in the same save.
Approve the OAuth token URL's host together with the type: without it the type
stays unavailable and the worker never contacts the token URL. A failed token
exchange shows as a connection-test or execution error naming the token request.

`icon` and `[icons]` need v0.20.0+ on the packer, servers and workers; older
hosts reject them as unknown fields. `plugin pack` reads each icon file
relative to the manifest, checks it and embeds cleaned SVG markup, so bundles
never carry paths. If packing fails, read the error: it names the element or
attribute that is not allowed, or the `plugin:` name missing from `[icons]`.
Icons are signed with the manifest, so changing one needs a new version.

For CI, check the `host.sh` pin of the selected `wormation/plugin-release-action`
release. Both its packer and its independent verifier must understand the new
manifest. Use Action v1.1.0+ with Wormation v0.17.1 for credentials and
v1.2.0+ (Wormation v0.19.0) for `tenant_hosts` or `hosts_from_credentials`,
v1.3.0+ (Wormation v0.20.0) for icons, v1.4.0+ (Wormation v0.22.0) for
connection fields, `expose` and OAuth, or use a matching local
`wormation-server plugin pack` and direct upload.

## Diagnose the first failing stage

For SDK upgrades, check the resolved `wormation-plugin-sdk` (Cargo or PyPI)
or `@wormation/plugin-sdk` (npm) in the lockfile. SDK 0.1.1 uses the same
`wormation:node@0.2.0` contract as 0.1.0. Rebuild from the locked packages
before packing. The manifest version identifies the plugin, not the SDK.

Run `wasm-tools component wit plugin.wasm` to inspect the compiled namespace.
New guests export `wormation:node/node@0.2.0`. A host pinned to the original
v0.17.0 tag still expects `rustmation:node/node@0.2.0`; update the CLI, CI
verifier, servers and workers together. The newer host accepts both namespaces.

Check component conversion and WIT imports for load errors; manifest kinds,
signature policy, immutable version conflicts and the 24 MiB component limit
for tenant upload errors. For missing palette entries check the current tenant,
activation and editor reload. For worker-only errors compare directory contents,
versions, ports, grants and limits. Verify a saved Start → plugin flow when
authorized. Report file paths, versions, actual test results and outstanding
deployment steps. Never claim a CLI pass proves tenant installation.

[Manifest and installation reference](https://docs.wormation.com/wormation/latest/plugins.html#plugin-manifest)
