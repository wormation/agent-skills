# Protocol 0.3.0 requirements

Every value a manifest can list in `[execution."<kind>"].requires`. Applies to
Wormation 0.78.0. Version 0.73.0 removed `approval` and `signed-response`. A declared lookup
with four distinct parents requires 0.68.0+ across the toolchain and fleet.
An OAuth type with `token_path` needs no value here, but 0.70.0+ throughout.

The manifest must equal what the host derives from the component.
`plugin_lab.py manifest --write` from `wormation-plugin-development` sets it, except
for protected HTTP. **Capability**
rows come from the descriptor's `requires`. **Schema** rows come from a property
in the config schema and must appear in the manifest only.

- **Since**: first release that accepts it. Upgrade the packer, CI verifier,
  server and all workers.
- **Grant**: an administrator approves it separately for each installed kind.
  Network access needs an approved destination. Only bound kinds need an account.
- **Dev link**: usable without grants on the listed server and worker versions.
  When only the link is unsupported, test an installed package on a host that
  meets **Since**. A 0.61 host cannot load `choices:<field>` by either method.

## Capabilities

| Requirement | Prerequisites | Since | Grant | Dev link |
|---|---|---|---|---|
| `clock` | — | 0.28 | No | Yes |
| `expressions` | — | 0.28 | No | Yes |
| `http` | Approved hosts | 0.28 | No | Yes |
| `batch` | Single `main` input | 0.28 | No | Yes |
| `binary-download` | No `batch` | 0.28 | Yes | 0.61+ |
| `binary-upload` | No `batch`, `automatic_retry = false` | 0.28 | Yes | 0.61+ |

## Schema properties

| Requirement | Schema property | Prerequisites | Since | Grant | Dev link |
|---|---|---|---|---|---|
| `paged-reads` | `pagedReads: true` | `batch`, `http` | 0.29 | No | Yes |
| `extended-pages` | `pageLimit: 100` | `paged-reads` | 0.30 | No | Yes |
| `random-hex` | `randomHex: true` | `batch`, `expressions` | 0.30 | No | Yes |
| `execution-metadata` | `executionMetadata: true` | `expressions` | 0.73 | No | Yes |
| `http-body-10m` | `httpBodyMiB: 10` | `batch`, `http` | 0.31 | No | Yes |
| `required-http-credential` | `requiredHttpCredential: true` | `http`, manifest `http_credential = true` | 0.31 | No | Yes |
| `github-api` | `forgeCredential: "githubApi"` | `required-http-credential` | 0.33 | Yes | 0.61+ |
| `gitlab-api` | `forgeCredential: "gitlabApi"` | `required-http-credential` | 0.33 | Yes | 0.61+ |
| `forgejo-api` | `forgeCredential: "forgejoApi"` | `required-http-credential` | 0.33 | Yes | 0.61+ |
| `http-alternative` | `httpAlternative: true` | `http`, no transfers, required authorization-code bindings at one fixed origin; pinned provider through 0.76.0 | 0.33 | Yes | 0.61+ |
| `download-envelope` | `downloadEnvelope: true` | `binary-download` | 0.33 | No | 0.61+ |
| `binary-upload-form-data` | `uploadFormats` contains `form-data` | `binary-upload` | 0.53 | Yes | 0.61+ |
| `binary-upload-raw` | `uploadFormats` contains `raw` | `binary-upload` | 0.53 | Yes | 0.61+ |
| `dependent-choices` | `dependsOn` on a select | — | 0.53 | No | Yes |
| `lookup:<profile>:<field>[:<parent>]` | `lookup`, `lookupParent` on a string field | `http`, `http_credential = true`, no plugin-defined binding | 0.53 | Yes | 0.61+ |
| `choices:<field>` | `lookups` keyed by string field | `http`, bound bearer/header/Basic/OAuth 1.0a/OAuth client credentials or native HTTP; no secret URL, protected HTTP or second plain route on that field | 0.62 | Yes | 0.62+ |
| `choices:<field>` | `lookups` with `publicHost` | One fixed DNS host, unbound kind, no workflow `http` required for choices. `bodyMiB: 10` needs `mapValues: true` and `http-body-10m`. | 0.71 | Yes | 0.71+ |
| `choices:<key>` | Scoped `lookups` with `target`, `connection`, `when` | `http`, bound connection, disjoint selectors and a separate grant per route. Bracketed parameters also require 0.67+. | 0.67 | Yes | 0.67+ |
| `callback-trigger` | `callbackTrigger` | Nothing else: no inputs, one `main` output, no credential, `automatic_retry = false` | 0.61 | Yes | 0.61+ |

## Extensions in 0.77.0

These reuse existing requirements. Upgrade the packer, CI verifier, editor,
server and all workers to Wormation 0.77.0+ before publishing.

- `http-alternative` also accepts plugin-owned OAuth bindings. Leave
  `http_credential` off. This grant does not authorize field lookups.
- `choices:<key>` with authorization code requires `http`, one required
  plugin or provider binding and a matching `auth.lookup` path. Shared
  accounts need a live link. Other shared provider types remain ineligible.
- `choices:<key>` can target a `keyValue` field with `widget: "columnMapping"`,
  `expression: true` and `templateKeyValues: true`. Declare `expressions`
  for per-item rendering. `a1Header` needs 0.77.0+ workers and adds no
  separate manifest requirement.

## Extensions in 0.78.0

These add no requirement but need 0.78.0+ on the same tools and services.

- `oauth1` credential types let the worker sign requests. They can also back `choices:<key>`.
- `connection` in a scoped lookup may list 2 to 16 distinct bound types. The
  route needs one grant and counts once toward the limit of 16.

## Protected HTTP

All come from `protectedHttp`, since 0.53, and need a grant and an installed
package, or a development link on 0.61+. The kind has `fields: []`, one `main` input and output, no automatic
retry, and also requires `http` and `required-http-credential`.

| Requirement | Used for |
|---|---|
| `protected-input` | Sending a stored protected value |
| `protected-capture` | Sealing one newly issued credential |
| `protected-consume` | Using a captured credential |
| `protected-forgejo-v2` | Any scoped Forgejo action, declared as an array |
| `protected-read` | Scoped reads with reviewed output fields |
| `protected-forgejo-sign` | Signed federation requests |

A signed Forgejo read, such as an ActivityPub outbox, needs `protected-forgejo-v2`,
`protected-read` and `protected-forgejo-sign` together. Match the exact set for
the chosen actions. `plugin pack` reports a mismatch.
