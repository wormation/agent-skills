---
name: wormation-plugin-packaging
description: Build, sign and test local .wormation-plugin bundles. Use for plugin pack and test, SDK 0.3.0 generated credential manifests, standalone providers and contract pins, WIT protocol compatibility, and diagnosing manifest errors, failed uploads or missing nodes from supplied evidence.
license: MIT
---

# Prepare a Wormation plugin release

Work locally from the supplied source, component or package. The deliverables
are a tested artifact and release notes for the operator. Deployment and
administration are outside this skill. Diagnose runtime issues from supplied
errors, versions and configuration. Use the user's `wormation-server` binary
or `WORMATION_SERVER` absolute path. Local CLI checks need no database.

## Check an SDK 0.4.0 upgrade

The SDK version, WIT protocol, plugin manifest version and host version are
independent. SDK 0.3.0 adds forms and build-time credential presets to both
worlds. Both WIT contracts match SDK 0.2.0. Keep the existing world when
adopting helpers.

1. Check the exact SDK version in `Cargo.lock`, `package-lock.json` or
   `uv.lock`. Use the installed package's WIT. Compare its `node.wit` digest
   with the [release manifest](https://github.com/wormation/plugin-sdk/releases/download/v0.4.0/release.json)
   for that version. For other SDK versions, select the matching release.
2. Rebuild and run `wasm-tools component wit plugin.wasm`. Match the **export**
   to the manifest before packing:

   | Export | World and Rust features with forms | WIT digest key | Manifest |
   |---|---|---|---|
   | `wormation:node/node@0.2.0` | `plugin`, `guest,forms` | `sha256` | Omit `protocol` and `execution` (Wormation 0.26+) |
   | `wormation:node/node@0.3.0` | `plugin-v3`, `guest-v3,forms` | `extensions["wit-v3"].sha256` | `protocol = "0.3.0"` and one matching execution table per kind (0.28+ with protocol enabled) |

3. If the export changed unexpectedly, check the guest imports, Rust features
   or the world passed to jco/componentize-py. Restore the intended build
   and recheck the export. Changing the manifest alone cannot change the WASM.
4. Compare old and new parsed `config-schema` objects. Preserve field order,
   defaults, selector values, expression flags and visibility. Run the SDK
   `schema` check on the whole object, including the 32 KiB UTF-8 limit.
   For large catalogues run this in a native test before packing.

## Check generated credential fragments

Run the helpers at build time with metadata only. Compare the output against
the corresponding keys in the parsed TOML or JSON **before** packing. Keep
the package ID, version, kinds, icons and execution policy in the manifest.

- **Plugin-owned account:** `connection` emits `credential_types` and
  `credential_bindings`. Check the bearer, API key header, Basic or OAuth
  client credentials mapping, field names, secrecy and bound kinds. The
  `header` preset uses the `value` role (default field `api_key`). Bindings
  default to required and `expose` defaults to false. Add host policy separately:
  exact `hosts` for a fixed `origin`, or `tenant_hosts` / `hosts_from_credentials`
  for `service_url`. Include any OAuth token host. Keep `http_credential` off.
- **Provider-owned account:** `provider` builds the consumer fragment below.
  Keep the provider's credential definitions and destination policy out of
  the consumer source manifest.

Helper validation checks the input shape and basic destination syntax.
Run `plugin pack` on the complete manifest and freshly built component to
check URLs, header restrictions, host policy, declared kinds and protocol.
Neither step grants access to a tenant account.

## Share accounts across independent plugins (v0.23.0+)

The packer and target runtime must support v0.23.0+. The data-only provider declares
`credential_provider = true`, `kinds = []`, credential types and destination
policy. Omit the component and bindings. Pack it first:

```sh
cli="${WORMATION_SERVER:-wormation-server}"
"$cli" plugin pack --manifest provider.toml --output accounts.wormation-plugin
```

Use the full `id@version#sha256` printed on stderr after `Credential provider:`.
SDK 0.3.0's `provider` requires a three-part numeric version and the canonical
contract digest (64 lowercase hex characters). A short `id@version` pin or a
digest computed from the file or empty component will fail validation or
packing. Generate each consumer's bindings, for example:

```python
from wormation_plugin_sdk.forms import provider

def orders_binding(pin):
    return provider({"pin": pin, "types": ["shop"], "kinds": ["shop.orders"]})
```

Merge `requires_provider` and `credential_bindings` into `orders.toml`.
Each requested type gets a binding for the supplied local kinds. Use
`"required": False` in the input dictionary only for an optional selection.
Supply the matching provider source to the packer:

```sh
cli="${WORMATION_SERVER:-wormation-server}"
"$cli" plugin pack --manifest orders.toml --component orders.wasm \
  --provider-manifest provider.toml --output orders.wormation-plugin
```

When signing, use the same key. Changes to types or host policy
require a new provider version and updated pins. Document the tenant package
dependencies: the provider comes first and remains disabled. Its destination
and type approvals are separate from each consumer's authorization in the
same tenant. Provider accounts outlive the last consumer.

## Check extended packages before release

For `plugin-v3`, compare each `[execution."local.kind"]` entry's
`automatic_retry` and `requires` with its descriptor. A 0.27 CLI cannot
verify this world. Pin a shared release action revision with a compatible
verifier. Check the digest file the build actually reads: a template can
pin `wit/node.wit` in `sdk-wit.sha256` and `wit-v3/node.wit` separately
in `clock-wit.sha256`.

For a data-only provider use `language: provider` or `auto` with a
provider-aware action. For a dependent guest include `provider.toml` beside
the manifest. Verify the canonical provider digest, not a hash of empty bytes.
Authorization-code consumers require a standalone provider and exact scope
and route bindings. Leave PKCE, consent and refresh to the host.

Check cluster activation separately from packing. A declaration does not
grant access: test the destination, credential and each `binary-download`,
`binary-upload` or `approval` grant for the installed qualified kind. Verify
revocation with a queued run. Keep compatible workers for pinned runs.

On Wormation 0.53+, schema `"uploadFormats":["form-data","raw"]` requires
`requires = ["binary-upload", "binary-upload-form-data", "binary-upload-raw"]`
for a transfer-only kind, with `automatic_retry = false` and no batch.
Remove unused formats from both lists. Verify that a mismatch fails packing.
Upgrade the verifier, server and workers first. Approve each operation on
the installed kind; a development link cannot exercise transfers.

## Verify protected HTTP

Use Wormation 0.53 or later. Match `http_credential = true`, `http`,
`required-http-credential` and the exact `protected-input`,
`protected-capture` or `protected-consume` requirements of each isolated
profile. Check rejection with one requirement removed. Install the exact
digest, grant each operation separately and test with distinct canaries.
Verify zero sends on unauthorized targets, sealed capture and authorized
consumption. A lost acknowledgement must block replay until reconciliation.
For scoped Forgejo arrays require `protected-forgejo-v2` plus each
applicable grant. Test `protected-read` with empty and duplicate results
and `protected-forgejo-sign` with two approved hosts, a dedicated actor,
an independent signature verifier and a mixed fleet denial.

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

## Verify HTTP integration output

Compare response fixtures with the actual `main` items. For new operations,
expect the parsed object directly and one item per top-level array element
in order. Preserve service fields named `body`, `headers` or `status`. Check
that only explicit full-response mode adds a `{status, headers, body}` wrapper
and keeps a list in one item. Use guest tests with mocked responses and
include a real call in the tenant checklist.

Changing the default wrapper or item count is a breaking change. Release a
new package version and keep the old version enabled for pinned flows and
runs. In a draft, check mappings such as `{{ $json.body.id }}` → `{{ $json.id }}`
and verify how many times downstream actions run for a list or `[]`. Where
supported, enable **Raw data (full response)** to retain the envelope.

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

**Verify credentials come before all configuration fields.** Include this
in the tenant handoff: in the sidebar and expanded inspector, check that one
connection picker precedes Resource, Operation and all other settings in
display and Tab order. Several compatible types share that picker. Unbound
kinds have none. The editor uses the host binding for placement; the guest
must omit `credential` from `fields`. Local `plugin pack` and `plugin test`
cannot verify the rendered order.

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
addresses are blocked by default. Where supported, they also need an
installation administrator's network allowlist for this tenant.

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

For link errors, compare the compiled export with the CLI, CI verifier,
server and worker versions. For helper errors, follow the field path
(`fields[2].default`, `credential_types.fields.value`, `requires_provider`)
back to the build inputs. If a valid schema exhausts fuel in `descriptors()`,
serialize static JavaScript and Python forms at module scope.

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
