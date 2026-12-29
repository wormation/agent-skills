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
| `oauth2_client_credentials` | fixed HTTPS `token_url`, or `token_path` below `service_url` (Wormation 0.70.0+, SDK 0.9.0+); optional `scope` | `client_id` (public), `client_secret` (secret) |
| `oauth1` | Wormation 0.78.0+, SDK 0.13.0+ | `consumer_key` (public), `consumer_secret`, `token`, `token_secret` (secret), `signature_method` (public select) |

For `oauth1`, `fields.signature_method` also takes `options` and `default`. It
offers only HMAC-SHA256 unless you list `HMAC-SHA1` too. Explain where the
service shows the four values. Up to seven `public_fields` remain.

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

## Offer OAuth access levels and a field lookup

Through Wormation 0.76.0, use a pinned provider for authorization code
and keep manual IDs. The features below require 0.77.0+ on the packer,
CI verifier, server, editor and all workers. Use protocol 0.3.0 with fixed hosts. Write the type in
the manifest; SDK 0.13.0 `connection` presets cover other strategies.

In the manifest's `[[credential_types]]` table, put the selector beside the
client fields. Keep these out of the node's `fields`:

```toml
fields = [
  { name = "client_id", label = "Client ID", secret = false },
  { name = "client_secret", label = "Client secret", secret = true },
  { name = "access", label = "Access", required = true, secret = false, default = "read", options = [{ value = "read", label = "Read only" }, { value = "edit", label = "Read and write" }] }
]
```

In `[credential_types.auth]` use `kind = "oauth2_authorization_code"`,
reference the two client field names, and set fixed HTTPS `authorization_url`
and `token_url`. Replace fixed `scope` and `routes` with:

```toml
permissions = [
  { value = "read", scope = "records.read", routes = [{ method = "GET", path = "/records" }] },
  { value = "edit", scope = "records.edit", routes = [{ method = "GET", path = "/records" }, { method = "POST", path = "/records" }] }
]
lookup = { path = "/folders", access = ["read", "edit"] }
```

Match each option to one permission. Start with the least access that works.
Each choice fixes its scopes and routes for the life of that credential.
Use separate types if each permission needs independent approval.

For the example above both scopes must already cover the folder picker.
Declare one required binding, `http` in the guest and `http` plus
`choices:folder` in the manifest. Use an editable string target:

```json
{"fields":[{"name":"folder","label":"Folder ID","type":"string"}],
 "lookups":{"folder":{"path":"/folders","items":"/folders","label":["/name"],"value":"/id"}}}
```

- Match the path exactly. Omit `connection` and `publicHost`. A shared
  provider account also needs a live link to the consumer.
- For a fixed grant already covering the picker use `lookup = { path = "/folders" }`.
  For a final parent ID such as `/books/{book}`, declare `book` earlier.
  An optional `id_url_prefix` accepts links starting with the given HTTPS
  prefix ending in `/`. Requests still go to the credential's API origin.
- If all options need additional consent, replace the example lookup with
  `lookup = { path = "/folders", scope = "folders.read" }`. Each option must
  have one base scope. Use a fixed path outside guest GET routes. Omit
  `access`, parent placeholders and URL prefixes in this case.
- For supported Google OAuth endpoints and origins, the host can supply a
  reusable client. Keep the conventional `client_id` and `client_secret`
  names. Never embed credentials or recreate the app selector in node fields.

Verify manual entry with lookup denied, a lookup allowed for only one
access level, and the behavior after switching accounts. Changing permission
requires a new credential. Authorizing the same credential again can renew
consent for a missing lookup scope.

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
