# Credential fragments and shared providers

Check generated credential metadata and pack a provider with its consumers.
Fragments need SDK 0.3.0; providers need Wormation 0.23 or later.

## Check generated fragments

Run the helpers at build time with metadata only. Compare the output against
the corresponding keys in the parsed TOML or JSON **before** packing. Keep
the package ID, version, kinds, icons and execution policy in the manifest.

- **Plugin-owned account:** `connection` emits `credential_types` and
  `credential_bindings`. Check the bearer, API key header, Basic or OAuth
  client credentials mapping, field names, secrecy and bound kinds. The
  `header` preset uses the `value` role (default field `api_key`). Bindings
  default to required and `expose` defaults to false. Add host policy separately:
  exact `hosts` for a fixed `origin`, or `tenant_hosts` / `hosts_from_credentials`
  for `service_url`. Include any OAuth token host. A
  `token_path` needs none, because it follows `service_url`. Keep `http_credential` off.
- **Provider-owned account:** `provider` builds the consumer fragment in the next section.
  Keep the provider's credential definitions and destination policy out of
  the consumer source manifest.

Helper validation checks the input shape and basic destination syntax.
Run `plugin pack` on the complete manifest and freshly built component to
check URLs, header restrictions, host policy, declared kinds and protocol.
Neither step grants access to a tenant account.

## Share accounts across independent plugins

The data-only provider declares
`credential_provider = true`, `kinds = []`, credential types and destination
policy. Omit the component and bindings. Pack it first:

```sh
cli="${WORMATION_SERVER:-wormation-server}"
"$cli" plugin pack --manifest provider.toml --output accounts.wormation-plugin
```

Use the full `id@version#sha256` printed on stderr after `Credential provider:`.
The SDK's `provider` requires a three-part numeric version and the canonical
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
dependencies: the provider comes first and remains disabled, because it only
holds definitions and has no nodes to enable. Its destination
and type approvals are separate from each consumer's authorization in the
same tenant. Provider accounts outlive the last consumer.

## Verify a provider in CI

For a data-only provider use `language: provider` or `auto` with a
provider-aware action. For a dependent guest include `provider.toml` beside
the manifest. Verify the canonical provider digest, not a hash of empty bytes.
Authorization-code consumers require a standalone provider and exact scope
and route bindings. Leave PKCE, consent and refresh to the host.

On Wormation 0.61+ a development link can use a consumer: keep the pinned
`provider.toml` beside its manifest, or link the provider's directory first.
Linked and installed plugins never share accounts, so also test the packages in a
tenant. Older hosts reject these links.

[Shared providers](https://docs.wormation.com/wormation/latest/development/plugin-auth.html#shared-provider)
