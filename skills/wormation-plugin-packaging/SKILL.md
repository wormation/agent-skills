---
name: wormation-plugin-packaging
description: Build, sign and test local .wormation-plugin bundles. Use for plugin pack and test, standalone credential providers, version compatibility and diagnosing manifest errors, failed uploads or missing nodes from supplied evidence.
license: MIT
---

# Prepare a Wormation plugin release

Work locally from the supplied source, component or package. The deliverables
are a tested artifact and release notes for the operator. Deployment and
administration are outside this skill. Diagnose runtime issues from supplied
errors, versions and configuration. Use the user's `wormation-server` binary
or `WORMATION_SERVER` absolute path. Local CLI checks need no database.

## Share accounts across independent plugins (v0.23.0+)

The packer and target runtime must support v0.23.0+. The data-only provider declares
`credential_provider = true`, `kinds = []`, credential types and destination
policy. Omit the component and bindings. In each consumer set
`requires_provider = "shop-accounts@1.0.0"` and bind the provider's type
IDs to the consumer's kinds with `[[credential_bindings]]`.

```sh
cli="${WORMATION_SERVER:-wormation-server}"
"$cli" plugin pack --manifest provider.toml --output accounts.wormation-plugin
"$cli" plugin pack --manifest orders.toml --component orders.wasm \
  --provider-manifest provider.toml --output orders.wormation-plugin
```

Pin the printed `id@version#sha256` in `requires_provider` for reproducible
builds. When signing, use the same key. Changes to types or host policy
require a new provider version and updated pins. Document the tenant package
dependencies: the provider comes first and remains disabled. Its destination
and type approvals are separate from each consumer's authorization in the
same tenant. Provider accounts outlive the last consumer.

## Check extended packages before release

For `protocol = "0.3.0"` inspect `wasm-tools component wit plugin.wasm`
for `wormation:node/node@0.3.0`. Build the `plugin-v3` world with SDK 0.2.0.
Compare each `[execution."local.kind"]` entry's `automatic_retry` and
`requires` with its descriptor. A 0.27 CLI cannot verify this world. Pin a
shared release action revision with a compatible verifier and, for JavaScript
or Python, pin the digest of `wit-v3/node.wit` in `sdk-wit.sha256`.

For a data-only provider use `language: provider` or `auto` with a
provider-aware action. For a dependent guest include `provider.toml` beside
the manifest. Verify the canonical provider digest, not a hash of empty bytes.
Authorization-code consumers require a standalone provider and exact scope
and route bindings. Leave PKCE, consent and refresh to the host.

Check cluster activation separately from packing. A declaration does not
grant access: test the destination, credential and each `binary-download`,
`binary-upload` or `approval` grant for the installed qualified kind. Verify
revocation with a queued run. Keep compatible workers for pinned runs.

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

## Document the release

- **Tenant package:** A node's `.wormation-plugin` is JSON containing the
  manifest and base64 component. Renaming a `.wasm` cannot produce this format.
  List the requested HTTPS hosts, credential types and affected kinds.
- **Directory plugin:** The artifact is the `.wasm` component itself, shared
  across tenants. Directory plugins lack the tenant credential picker.
- **Upgrade:** Bump the manifest version, rebuild and test. Saved nodes pin the
  version and component digest. Note that existing flows and runs depend on
  the previous version remaining enabled. A new version needs its own activation
  and draft verification.

## Check credential compatibility

For generic HTTP credentials use `http_credential = true` with an exact hostname
in `hosts`. The grant covers every kind in the tenant package version.
Directory loading has no saved credential grant. For a missing picker,
check the pinned version and its approvals. For a failed call, compare
the request's scheme, hostname and port with the credential's exact origin.

For node packages with `credential_types`, check that `credential_bindings`
cover each type and `http_credential` is false or omitted. Bindings for the
same kind must agree on `required`. Activation requires server support,
at least one live worker and support from all workers. A fixed destination
requires separate approvals for the exact host and each needed type.
`test_path` makes an inline connection test available to the user.
For an upgrade, existing selections remain pinned to
the old version. An administrator can reuse compatible credentials
under **Manage capabilities → Reuse existing credentials** instead of creating
new ones; a changed field, strategy, destination policy or test path makes a
credential incompatible.

With `hosts_from_credentials`, only the type needs approval and a credential's
Service URL may be any public HTTPS origin. With `tenant_hosts`, the exact
hostname must be on the tenant's list. For a failed authenticated call,
compare the node's base URL with the credential's Service URL. Private
networks stay blocked for tenant packages in every mode.

Changing a Service URL requires re-entering secrets in the same save.
Without approval for the OAuth token URL's host, the type
stays unavailable and the worker never contacts the token URL. A failed token
exchange shows as a connection-test or execution error naming the token request.

## Check icons and CI

`plugin pack` reads each icon file relative to the manifest, checks it
and embeds cleaned SVG markup, so bundles
never carry paths. If packing fails, read the error: it names the element or
attribute that is not allowed, or the `plugin:` name missing from `[icons]`.
Icons are signed with the manifest, so changing one needs a new version.

For CI, check the `host.sh` pin of the selected `wormation/plugin-release-action`
release. Both its packer and its independent verifier must understand the new
manifest. For unknown fields, compare the CI pin with the deployed servers
and workers. Use a compatible release or a matching local
`wormation-server plugin pack`.

## Diagnose the first failing stage

For SDK upgrades, check the resolved `wormation-plugin-sdk` (Cargo or PyPI)
or `@wormation/plugin-sdk` (npm) in the lockfile. SDK 0.1.1 uses the same
`wormation:node@0.2.0` contract as 0.1.0. Rebuild from the locked packages
before packing. The manifest version identifies the plugin, not the SDK.

Run `wasm-tools component wit plugin.wasm` to inspect the compiled namespace.
Default SDK guests export `wormation:node/node@0.2.0`. For link errors, verify that
the CLI, CI verifier, servers and workers support the compiled contract.

Check component conversion and WIT imports for load errors; manifest kinds,
signature policy, immutable version conflicts and the 24 MiB component limit
for tenant upload errors. For missing palette entries check the current tenant,
activation and editor reload. If a node appears in the wrong section, check
the guest descriptor's `category` for that kind. Service integrations belong
in `Integrations`; see `wormation-plugin-development` for category examples.
For worker-only errors compare directory contents,
versions, ports, grants and limits in the supplied evidence. Report file paths,
versions, actual test results and outstanding tenant checks. A CLI pass does
not prove tenant installation.

[Manifest and installation reference](https://docs.wormation.com/wormation/latest/plugins.html#plugin-manifest)
