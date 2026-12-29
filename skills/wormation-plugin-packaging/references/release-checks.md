# Release checks

Checks before handing a package to an operator. Versions are named per feature.

## Verify HTTP integration output

Compare response fixtures with the actual `main` items. For new operations,
expect the parsed object directly and one item per top-level array element
in order. Preserve service fields named `body`, `headers` or `status`. Check
that only explicit full-response mode adds a `{status, headers, body}` wrapper
and keeps a list in one item. Use scripted replies in
`plugin_lab.py` from `wormation-plugin-development` and
include a real call in the tenant checklist.

Changing the default wrapper or item count is a breaking change. Release a
new package version and keep the old version enabled for pinned flows and
runs. In a draft, check mappings such as `{{ $json.body.id }}` → `{{ $json.id }}`
and verify how many times downstream actions run for a list or `[]`. Where
supported, enable **Raw data (full response)** to retain the envelope.

## Check protocol 0.3.0 packages

Compare each `[execution."local.kind"]` entry's `automatic_retry` and `requires`
with its descriptor and schema. A 0.27 CLI cannot verify this world. Use a CLI
that supports every listed requirement.

Check cluster activation separately from packing. A declaration does not
grant access: test the destination, credential and each `binary-download`
or `binary-upload` grant for the installed qualified kind. Verify
revocation with a queued run. Keep compatible workers for pinned runs.

On Wormation 0.53+, schema `"uploadFormats":["form-data","raw"]` requires
`requires = ["binary-upload", "binary-upload-form-data", "binary-upload-raw"]`
for a transfer-only kind, with `automatic_retry = false` and no batch.
Remove unused formats from both lists. Verify that a mismatch fails packing.
Upgrade the verifier, server and workers first. Approve each operation on
the installed kind. A development link (0.61+) runs transfers without approval,
so it does not test the grants.

## Verify service lookups

For a public lookup check `publicHost` against fixed hosts, the lack of
credentials and the individual `choices:<field>` grant. Verify the size
limit and private-address denial. Require Wormation 0.71.0+ throughout,
including the independent verifier. Release action v1.22.0 uses 0.78.0.
Test the 2 MiB default. Only a public map on a kind with `http-body-10m`
can request `bodyMiB: 10`. Verify that a download-only kind keeps its grants.

For connection lookups expect `http` in the guest and `http` plus one `choices:<key>` per `lookups`
entry in the kind's manifest. For two keys targeting `sku`, verify both
grants. Remove one requirement in a disposable copy and confirm packing fails.

Check the local packer, CI build and independent verifier, editor, server and
every worker. Plain connection routes need Wormation 0.62.0+. Scoped routes
or bracketed parameter names require 0.67.0+, even for a single route.
Four distinct parents require 0.68.0+, including optional parents. For public
and connection routes pin both jobs to the reviewed [plugin-release-action v1.22.0 commit](https://github.com/wormation/plugin-release-action/commit/27380dc8b9c828b758380b9efeb2ce707b4b221e)
or verify that a successor meets the same minimum. Column mapping,
`a1Header` and OAuth lookups require 0.77.0+; v1.20.0 and older reject them.
OAuth 1.0a types and shared lookups require 0.78.0+; v1.21.0 and older reject them.
Check both CI jobs with the actual component and manifest before release.

Have the operator review the route, projection and any selected account for each
installed version. Withhold one grant, approve it and then revoke it. Check
manual entry throughout and one GET per explicit lookup. A string field
saves the selected ID. A column mapper saves only mapped columns and the
match selection. Test missing and reordered headers, the fallback mode
and compatibility with drafts that omit newer fields.
Switch connection, operation and store; verify the approved route cannot
authorize another route and stale results cannot cross scopes.
A development link trusts its manifest and cannot verify installed grants.

## Verify protected HTTP

Use Wormation 0.53 or later. Match `http_credential = true`, `http`,
`required-http-credential` and the exact `protected-input`,
`protected-capture` or `protected-consume` requirements of each isolated
profile. Check rejection with one requirement removed. Install the exact
digest, grant each operation separately and test with distinct canaries.
Verify zero sends on unauthorized targets, sealed capture and authorized
consumption. A lost acknowledgement must block replay until reconciliation.
For scoped Forgejo arrays require `protected-forgejo-v2` plus each
applicable grant. Test `protected-read` with empty and duplicate results,
that no token fragment appears in the output,
and `protected-forgejo-sign` with two approved hosts, a dedicated actor,
an independent signature verifier and a mixed fleet denial.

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
addresses are blocked by default. Where supported, they also need an
installation administrator's network allowlist for this tenant.

## Check icons and CI

`plugin pack` reads each icon file relative to the manifest, checks it
and embeds cleaned SVG markup, so bundles
never carry paths. If packing fails, read the error: it names the element or
attribute that is not allowed, or the `plugin:` name missing from `[icons]`.
Icons are signed with the manifest, so changing one needs a new version.

For CI, check the `tools.json` host pin of the selected `wormation/plugin-release-action`
release. Both its packer and its independent verifier must understand the new
manifest. For unknown fields, compare the CI pin with the deployed servers
and workers. Use a compatible release or a matching local
`wormation-server plugin pack`.

[Install and manage plugins](https://docs.wormation.com/wormation/latest/marketplace/plugins.html)
