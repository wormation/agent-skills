# Credential forms and protected actions

Fields for a saved account, generated with SDK 0.3.0 or later at build time.
Account fields belong in the manifest, never in the node form.

## Separate credentials from node settings

For an API key, use the saved credential editor. A masked or hidden config
field still stores its value in the flow. The host injects the
optional `credential` picker for every kind after a tenant admin grants
`http_credential` and the requested host. Reserve `credential` and
`$expressions` in guest forms.
Offline `plugin test` cannot verify the tenant's picker.

For tenant packages, define `credential_types` and `credential_bindings`
in the manifest for service-specific fields. Bind only the kinds that need the
picker. `required` defaults to true. Each declared field has `name`, `label`
and `secret`. Keep tokens and passwords secret. Do not mix this with the generic
HTTP grant. Check type approval and any required destination approvals.
Bound nodes offer inline creation and, with `test_path`, a connection test.
Offer **Anonymous** only for optional bindings. In the credential editor,
show the destination or Service URL first, then authentication fields and
public account settings.

## Generate a plugin-owned connection

Call `connection` in a build script. Rust takes `forms::connection(&spec)?`
with a `serde_json::Value`; JavaScript and Python take `f.connection(spec)`.
Use only metadata. `fields` maps **auth roles** to name, label, description
or placeholder overrides. The preset assigns secrecy. Never supply credential
values or secret defaults.

| `kind` | Additional input | Auth roles |
|---|---|---|
| `bearer` | — | `token` (secret) |
| `header` | `header`, e.g. `X-Api-Key` | `value` (secret; default field name `api_key`) |
| `basic` | — | `username` (public), `password` (secret) |
| `oauth2_client_credentials` | fixed HTTPS `token_url`, or `token_path` below `service_url` (Wormation newer than 0.69.0 and SDK newer than 0.8.0); optional `scope` | `client_id` (public), `client_secret` (secret) |

For a shop, store the URL, token and default store in Credentials. Ask for
the SKU and optional store override on the node. Example build step:

```python
from wormation_plugin_sdk import forms as f

fragment = f.connection({
    "kind": "bearer", "id": "shop", "label": "Shop", "kinds": ["shop.product"],
    "service_url": {"label": "Shop URL", "path": True},
    "fields": {"token": {"label": "Shop access token"}},
    "public_fields": [{"name": "store", "label": "Default store", "required": False}],
    "expose": True,
})
```

Merge the returned `credential_types` and `credential_bindings` into the
source manifest before packing. Choose exactly one destination input:

- `service_url` describes the host-managed URL field. Set `path` to true
  for a base path. Declare `hosts_from_credentials` for the selected
  credential's destination or `tenant_hosts` for administrator-listed hosts.
- `origin` is a fixed HTTPS origin without a path. List its exact host in `hosts`.

List the OAuth token host too. Use `test_path` only for a safe relative GET.

`expose` defaults to false. Enable it only if the guest needs the public
connection: `config.credential` then includes the local type ID, origin,
URL and **all** public fields. `public_fields` supports up to eight extra
settings, with optional string defaults and `options` for a select.
The host handles secrets and authentication.

## Bind a shared account

For independent plugins sharing accounts, define the fields and destination
policy once in a data-only provider. Use `provider` in **each consumer's**
build script. Pass the full `id@version#sha256` printed when packing the
provider, plus `types` and `kinds`. For example:

```js
import { provider } from "@wormation/plugin-sdk/forms";
const productBinding = pin => provider({
  pin, types: ["shop"], kinds: ["shop.product"],
});
```

This returns only `requires_provider` and `credential_bindings`. Compare the
parsed manifest with the generated fragment and use `plugin pack` with
`--provider-manifest`. Check provider approval and each consumer's access
separately. The SDK checks metadata; the packer checks the complete manifest,
including URLs, headers, destination policy and the provider contract.

## Configure protected actions

Requires protocol 0.3.0 and Wormation 0.53 or later.

Leave `fields` empty for `protectedHttp`. An administrator binds a dedicated
connection, concrete target and separate protected input or new destination.
The host supplies `credential`, `binding` and `confirm` selectors to editors.
Changing target requires fresh confirmation. Never put secret fields, custom
paths, expressions or a raw data switch on these forms. Require rebinding
after a tenant import. An uncertain write needs operator reconciliation.
For scoped Forgejo groups, the administrator binds exactly one action from
the `protectedHttp` array. Use the host selectors even for projected reads.
Check the actor and receiver for federation. Keep GPG challenges and external
proofs in their separate protected credentials.

[Authentication contracts](https://docs.wormation.com/wormation/latest/development/plugin-auth.html)
