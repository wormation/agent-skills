# Sign requests with OAuth 1.0a

For services that issue a consumer key, consumer secret, access token and token
secret, such as Magento integrations. The worker signs every request; the guest
sees neither the secrets nor the signature. Requires Wormation 0.78.0+ on the
packer, CI verifier, server, editor and all workers. The host refuses approval
while an older worker is online.

```toml
hosts_from_credentials = true

[[credential_types]]
id = "integration"
label = "Shop integration (OAuth 1.0a)"
expose = true
test_path = "/rest/V1/store/storeViews"
service_url = { label = "Shop URL", path = true }
fields = [
  { name = "consumer_key", label = "Consumer key", secret = false },
  { name = "consumer_secret", label = "Consumer secret", secret = true },
  { name = "token", label = "Access token", secret = true },
  { name = "token_secret", label = "Access token secret", secret = true },
  { name = "signature_method", label = "Signature method", secret = false, default = "HMAC-SHA256", options = [
      { value = "HMAC-SHA256", label = "HMAC-SHA256 (recommended)" },
      { value = "HMAC-SHA1", label = "HMAC-SHA1 (older services)" } ] },
]
auth = { kind = "oauth1", consumer_key = "consumer_key", consumer_secret = "consumer_secret", token = "token", token_secret = "token_secret", signature_method = "signature_method" }

[[credential_bindings]]
type = "integration"
kinds = ["acme.orders"]
required = true
```

SDK 0.13.0 generates this fragment, except `hosts_from_credentials`, with
`connection` and `kind: "oauth1"`. By default it offers only HMAC-SHA256.
On older SDKs write the TOML directly.

## Rules

- All five names in `auth` must be distinct. The three secrets and the consumer
  key are required, without defaults or options.
- The signature method is a required public field with a default. It may offer
  `HMAC-SHA256`, `HMAC-SHA1` or both. Offer SHA-1 only if the service needs it.
  The worker never switches methods by itself.
- The signature method counts as one of the eight public connection fields,
  which leaves seven.
- Send requests without an `Authorization` header. The host refuses `oauth_*`
  query parameters and form-encoded bodies. JSON bodies work but are not signed.
- Only existing tokens are supported. The user authorization steps of OAuth 1.0a
  and signatures for the built-in HTTP node are not.

To accept a bearer token as well, add a second type and binding for the same
kinds with the same `required` value. One scoped lookup can serve both types:
`"connection": ["token", "integration"]`.

## Test

Check a read, a write, page two and a query with brackets, spaces and `+`
against a disposable installation. Then try a wrong token secret and, if offered,
the other signature method. A 400 or 401 usually means wrong values, a different
signature method, clock drift or a proxy that changes the scheme, host, path or query.

Magento sorts decoded parameter names, RFC 5849 the encoded ones. Mixing `[1]`
and `[10]` in one search breaks the signature. Number eleven or more filter
groups, filters or sort orders with equal width, for example from 10.

Changing the Service URL or consumer key requires all three secrets again.
Remove the package before rolling back to a version below 0.78.0.

[Request signing](https://docs.wormation.com/wormation/next/development/plugin-auth.html#oauth1)
