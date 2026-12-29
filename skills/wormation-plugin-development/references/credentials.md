# Credentials and destinations

How to declare accounts and destinations in the manifest. The host stores
secrets and applies authentication; the guest never sees them. Minimum versions
are named per feature.

## Choose a declaration

| Case | Manifest |
|---|---|
| Offline transform | `hosts = []`, no credentials |
| Public API | Exact `hosts` only |
| Any saved HTTP credential, for every kind | `http_credential = true` |
| A service account for selected kinds | `credential_types` and `credential_bindings` |
| One account for several independent plugins | A credential provider and `requires_provider` |

Use `connection` and `provider` for supported presets. Write authorization-code
types directly in the manifest. Check the parsed manifest with `plugin pack`.

After installation an administrator approves each fixed host and each credential
type. Until then the account is unavailable. The local CLI cannot test this.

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

To make this saved credential mandatory, use protocol 0.3.0, set
`requiredHttpCredential: true` at the top level of the config schema and require
`required-http-credential`. Without a selection the host stops before the guest
runs. The default protocol can only offer it as optional; return an execution
error for a 401.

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

Other strategies for the same `auth` key:

| Case | `auth` |
|---|---|
| Fixed scheme, e.g. `Token <key>` | `{ kind = "header", name = "Authorization", prefix = "Token ", value = "api_key" }` |
| Secret in the URL path (protocol 0.3.0) | `{ kind = "secret_path", token = "key", prefix = "bot", path = "/sendMessage" }` |
| OAuth 1.0a with existing tokens (0.78.0+) | `{ kind = "oauth1", … }`, see `oauth1.md` |
| Complete webhook URL as secret (protocol 0.3.0) | `{ kind = "webhook", url = "key", paths = ["/api/webhooks"], query = "wait=true" }` |

`header` accepts `X-` names, `Authorization` and `xc-token`. The two secret URL
strategies need a fixed origin and a required binding, allow only POST with
`Content-Type` and `Accept`, and cannot have a `test_path`.

## Connect to self-hosted services

If each installation has its own host (a shop system, self-managed GitLab),
omit `origin` from the credential type and leave `hosts` empty:

- `hosts_from_credentials = true`. Each credential stores a
  *Service URL*, any public HTTPS origin. On each run the plugin may call the
  URL of the credential selected on the node, and no other credential's URL.
  Nothing to approve per host.
- `tenant_hosts = true`. The administrator lists exact host names
  under Manage capabilities; Service URLs must be on them. Also works with
  `http_credential = true`, e.g. for OAuth 2 client credentials.

Both may be set. A fixed `origin` still needs its exact host in `hosts`, and
`origin` is reserved as a field name. Read the base URL from the selected
connection (next section). An authenticated request to another origin fails.

With protocol 0.3.0, authenticated requests must stay below a configured base path.

## Describe a connection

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

For machine-to-machine OAuth use
`auth = { kind = "oauth2_client_credentials", client_id = "client_id",
client_secret = "client_secret", token_url = "https://auth.example.com/token",
scope = "read" }` with a public `client_id` and secret `client_secret` field.
The token URL must be HTTPS on a host listed in `hosts`; the administrator
approves it with the type. The worker exchanges, stores and refreshes the token
and applies it as Bearer on the credential's origin; the guest never sees it.

If each installation of a service issues its own tokens, as Shopware does, use
`token_path = "/oauth/token"` instead of `token_url`. The worker appends it to
the Service URL, including its base path. Leave out `origin`, set
`hosts_from_credentials` or `tenant_hosts`, and use `service_url.path = true`
if the API has a base path. Approving the destination covers the token request,
so list no token host. Never ask users to paste a short-lived token or a
separate token URL. This needs Wormation 0.70.0+ on the packer,
verifier, server and all workers, and SDK 0.9.0 for the helpers.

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

## Use OAuth with user consent

Through Wormation 0.76.0 use a standalone provider with a fixed origin, one
scope and explicit routes per type, and pin it from protocol 0.3.0 consumers.
For development links (0.61+), supply `provider.toml` or link the provider first.
Wormation 0.77.0+ also supports plugin-owned `oauth2_authorization_code` types,
selectable access levels and dedicated GET lookups. Read `oauth-permissions.md`
for a manifest and checks. The host owns PKCE, consent and refresh.

To also accept an existing HTTP credential at the same origin, set
`httpAlternative: true` and require `http-alternative`. Leave `http_credential` off.

## Use GitHub, GitLab or Forgejo credentials

To reuse Wormation's built-in forge credentials, set `requiredHttpCredential: true`
and `forgeCredential` to `githubApi`, `gitlabApi` or `forgejoApi` in the schema:

```toml
http_credential = true
hosts = ["api.github.com"]

[execution."acme.issues"]
automatic_retry = false
requires = ["http", "required-http-credential", "github-api"]
```

Use `gitlab-api` or `forgejo-api` for the others and `tenant_hosts = true` for
self-managed servers. The host sets the authentication header within the
credential's API root. The administrator approves the forge operation per kind.
File reads also need `binary-download`.

[Authentication contracts](https://docs.wormation.com/wormation/latest/development/plugin-auth.html)
