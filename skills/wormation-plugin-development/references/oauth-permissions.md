# Design a plugin that requests user consent

Use `oauth2_authorization_code` when a person authorizes access to an
account. For a service authenticating as itself, use `oauth2_client_credentials`.

**Choose the target first.** Through Wormation 0.76.0, define the account
in a standalone provider and pin it from protocol 0.3.0 consumers. Use one
fixed scope and route list per type. Plugin-owned authorization code,
selectable permissions, OAuth lookups and `consumer_hosts` require 0.77.0+
on the packer, CI verifier, server, editor and all workers. Upgrade every
worker before approving a type with selectable permissions. Keep the existing package and pin available for older workflows.

## Write the manifest

This example binds one account to a records node. The service grants
`records.read` for reads and `records.edit` for both reads and writes.
Check the service's actual scopes. The credential picker owns the access
choice, so omit `credential`, `access` and client details from node fields.

```toml
id = "records"
version = "1.0.0"
protocol = "0.3.0"
kinds = ["acme.records"]
hosts = ["api.acme.example", "auth.acme.example"]

[execution."acme.records"]
automatic_retry = false
requires = ["http", "choices:folder"]

[[credential_bindings]]
type = "records"
kinds = ["acme.records"]
required = true

[[credential_types]]
id = "records"
label = "Acme Records"
origin = "https://api.acme.example"
fields = [
  { name = "client_id", label = "Client ID", secret = false },
  { name = "client_secret", label = "Client secret", secret = true },
  { name = "access", label = "Access", secret = false, required = true, default = "read", options = [{ value = "read", label = "Read only" }, { value = "edit", label = "Read and write" }] }
]

[credential_types.auth]
kind = "oauth2_authorization_code"
client_id = "client_id"
client_secret = "client_secret"
authorization_url = "https://auth.acme.example/authorize"
token_url = "https://auth.acme.example/token"
permissions = [
  { value = "read", scope = "records.read", routes = [{ method = "GET", path = "/records" }] },
  { value = "edit", scope = "records.edit", routes = [{ method = "GET", path = "/records" }, { method = "POST", path = "/records" }] }
]
lookup = { path = "/folders", access = ["read", "edit"] }
```

Declare `http` in the guest descriptor. Keep `automatic_retry` false for
writes. Use fixed HTTPS endpoints without query strings. List the API,
authorization and token hosts. Leave `tenant_hosts`, `hosts_from_credentials`
and `http_credential` off. Send API requests without auth headers. The host
handles PKCE, consent, token exchange and refresh. Set `offline = true` only
if the service expects `access_type=offline` and `prompt=consent`.

## Choose the permission model

- **One fixed grant:** omit the `access` field and `permissions`. Set
  `scope = "records.read"` and `routes = [{ method = "GET", path = "/records" }]`
  under `[credential_types.auth]`. If the grant covers the picker on a
  compatible host, use `lookup = { path = "/folders" }`.
- **Selectable access:** supply 2–32 unique options. Match `access` values
  exactly to the `permissions` entries. Omit top-level `scope` and `routes`.
  Each entry needs a distinct scope set: one scope or two distinct scopes
  in lexical order separated by one space. Changing access requires a new
  credential and consent. Use separate types for separate type approvals.
- **Routes:** each permission allows 1–32 method/path pairs. A path covers
  itself and descendants at a slash boundary. Keep it narrow. Every option
  must allow GET on `test_path` if you provide a connection test.

## Declare the picker in the guest

For the manifest above, the API returns `{"folders":[{"id":"f1","name":"Sales"}]}`.
Use this config schema:

```json
{"fields":[{"name":"folder","label":"Folder ID","type":"string"}],
 "lookups":{"folder":{"path":"/folders","items":"/folders",
                      "label":["/name"],"value":"/id"}}}
```

The route key produces `choices:folder` in the manifest. Bind exactly one
required OAuth type to this kind. Match the credential's lookup path exactly.
Omit `publicHost` and scoped `connection` alternatives. The lookup grant
allows the worker to fetch choices; the guest still needs its own API routes.
Keep manual IDs usable if the picker is unavailable.

Choose **one** lookup policy:

- **Existing consent:** for selectable access, list only the choices that
  already cover the lookup in `lookup.access`. Omit `access` for a fixed grant.
  To accept a parent ID or URL, use e.g.
  `lookup = { path = "/books/{book}", access = ["read"], id_url_prefix = "https://app.acme.example/books/" }`.
  Declare `book` as an earlier string field and use the identical path in
  `lookups`. The sole placeholder must be the final segment. The host extracts
  one ID (1–256 ASCII letters, digits, `_` or `-`) and calls the API origin.
  Supply a canonical HTTPS prefix ending in `/` without query or fragment.
- **Extra consent:** with selectable permissions, replace the example lookup
  with `lookup = { path = "/folders", scope = "folders.read" }`. Each option
  must have one base scope. All options request the additional scope. Use a
  fixed path outside every guest GET route. Omit `access` and `id_url_prefix`.
  Existing accounts may need renewed consent for the picker.

## Share only what the integration needs

Use a pinned provider when independent packages must share the same account.
Put `credential_types` and the full host policy in the provider. Keep bindings
and execution policy in the consumer. A top-level `consumer_hosts` array can
request a nonempty subset of the provider's fixed hosts covering every bound
API, consent and token endpoint. The pin still covers the full contract.
Provider-backed pickers require an active account link.

For eligible Google integrations, declare the service credential in the
plugin. The host can offer a reusable OAuth client when `client_id` and
`client_secret` use those names, the consent and token URLs match its Google
preset and it recognizes the API origin. Current HTTPS origins use
`www.googleapis.com`, `gmail.googleapis.com`, `sheets.googleapis.com` or
`youtube.googleapis.com`. Each credential has its own consent.
Avoid new dependencies on the retired `google` provider.

## Test before release

Pack the component and manifest together. Test each operation with scripted
replies, including an API denial. Check that the guest stops after a denied
request. Ask the operator to verify read-only versus write
access, refresh, denied lookup, missing scope and revoked provider link where
applicable. Offline tests cannot establish consent or prove tenant grants.
