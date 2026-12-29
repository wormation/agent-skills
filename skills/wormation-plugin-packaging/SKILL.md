---
name: wormation-plugin-packaging
description: Build, sign and test local .wormation-plugin bundles. Use for plugin pack and test, release pipelines on GitHub, GitLab and Forgejo, SDK upgrades, generated credential manifests, standalone providers and contract pins, WIT protocol compatibility, and diagnosing manifest errors, failed uploads or missing nodes from supplied evidence.
license: MIT
---

# Prepare a Wormation plugin release

Work locally from the supplied source, component or package. The deliverables
are a tested artifact and release notes for the operator. Deployment and
administration are outside this skill. Diagnose runtime issues from supplied
errors, versions and configuration. Use the user's `wormation-server` binary
or `WORMATION_SERVER` absolute path. Local CLI checks need no database.

## Open references when needed

Read a file only when its condition applies. A default package needs none.

| Read | When |
|---|---|
| [sdk-upgrade.md](references/sdk-upgrade.md) | The SDK or protocol changed since the last release |
| [credential-providers.md](references/credential-providers.md) | The package generates credential metadata, binds OAuth permissions, restricts consumer hosts or shares an account |
| [requirements.md](references/requirements.md) | The manifest has `protocol = "0.3.0"` |
| [release-checks.md](references/release-checks.md) | Releasing an integration that uses HTTP, scoped or field-based lookups, credentials, icons, protected requests or CI |
| [publishing.md](references/publishing.md) | Setting up CI releases or publishing on GitHub, GitLab or Forgejo |
| [troubleshooting.md](references/troubleshooting.md) | A build, pack, upload, editor or run step fails |

## Always follow

- **Never print, commit or ask for a signing seed or credential.**
- **Never replace a released version.** Bump the version for every change. Keep
  the previous version enabled for pinned flows and runs.
- **Check versions everywhere the package is read:** local CLI, CI packer, CI
  verifier, server and all workers. Each must support every feature used.
- **A CLI pass does not prove tenant installation.** It has no credentials, HTTP
  grants or editor. Report those checks as open.
- **Never repeat a write with an unknown outcome** while testing. Check the
  service first.
- **Credentials come before all configuration fields.** The guest must omit
  `credential` from `fields`; ask the operator to check the order in the editor.

## Match component and manifest

Run `wasm-tools component wit plugin.wasm` and compare the export:

| Export | Manifest |
|---|---|
| `wormation:node/node@0.2.0` | Omit `protocol` and `execution` (Wormation 0.26+) |
| `wormation:node/node@0.3.0` | `protocol = "0.3.0"` and one matching execution table per kind (0.28+, protocol activated) |

Changing the manifest cannot change the component. Rebuild instead. If the project
or the installed `wormation-plugin-development` skill has `plugin_lab.py`, run
`uv run plugin_lab.py manifest` to list mismatches and add `--write` to update
kinds, protocol and execution policies. Review hosts and bindings manually.

For `execution-metadata`, use Wormation 0.73.0+ throughout and test both a
valid and a missing public Admin UI origin. This release rejects `approval`
and `signed-response`. Replace these with a review link and built-in Approval.

For `publicHost`, require Wormation 0.71.0+ on the packer, independent
verifier, server, editor and all workers. Check the fixed host, unbound kind
and individual `choices:<field>` grants. Keep manual input available.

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

Only when the user requests signing, append `--signing-key /path/to/seed` to `pack`.
Use an existing protected file containing a hex Ed25519 seed paired with the
server's trusted public key. Never print or commit the seed or ask for it in
chat. Changing the component or manifest requires signing again.

The manifest is limited to 96 KiB including icons and the component to 24 MiB.

## Document the release

- **Tenant package:** A node's `.wormation-plugin` is JSON containing the
  manifest and base64 component. Renaming a `.wasm` cannot produce this format.
  List the requested HTTPS hosts, credential types and affected kinds.
  For each `choices:<key>` grant, identify the GET route and target field.
- **Directory plugin:** The artifact is the `.wasm` component itself, shared
  across tenants. Directory plugins lack the tenant credential picker.
- **Upgrade:** Bump the manifest version, rebuild and test. Saved nodes pin the
  version and component digest. Note that existing flows and runs depend on
  the previous version remaining enabled. A new version needs its own activation
  and draft verification.

Report file paths, versions, actual test results and outstanding tenant checks.

[Manifest and installation reference](https://docs.wormation.com/wormation/latest/plugins.html#plugin-manifest)
