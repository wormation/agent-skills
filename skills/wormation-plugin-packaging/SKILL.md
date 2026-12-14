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

## Diagnose the first failing stage

Check component conversion and WIT imports for load errors; manifest kinds,
signature policy, immutable version conflicts and the 24 MiB component limit
for tenant upload errors. For missing palette entries check the current tenant,
activation and editor reload. For worker-only errors compare directory contents,
versions, ports, grants and limits. Verify a saved Start → plugin flow when
authorized. Report file paths, versions, actual test results and outstanding
deployment steps. Never claim a CLI pass proves tenant installation.

[Manifest and installation reference](https://docs.wormation.com/wormation/latest/plugins.html#plugin-manifest)
