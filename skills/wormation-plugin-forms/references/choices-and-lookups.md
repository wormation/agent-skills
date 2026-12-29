# Searchable, dependent and remote choices

## Pick the smallest option

| Need | Use | Manifest requirement |
|---|---|---|
| Find an option in a long list | `searchable` | None; older editors show a plain select |
| Options that depend on another select | `dependsOn` and `parents` | `dependent-choices` |
| Values from a built-in profile | `lookup` | `lookup:<profile>:<field>[:<parent>]` |
| One connection GET per field (0.62+) | `lookups` keyed by field | `http`, `choices:<field>` |
| GET routes by connection and operation (0.67+) | `lookups` keyed by route | `http`, `choices:<key>` per route |
| Public GET on an unbound kind (0.71+) | `lookups` keyed by string field, one fixed `publicHost` | `choices:<field>` per route |
| Ordered destination columns (0.77+) | `columnMapping` with a declared GET | `choices:<key>` plus the route's prerequisites |
| Any other live data | A text field with help | None |

## Search operations locally

For large forms, filter a single literal Operation by the preceding literal
Resource. For example, with the JavaScript forms module `f`:

```js
const fields = [
  f.resource([f.option("issues", "Issues"), f.option("pulls", "Pull requests")]),
  f.searchable(f.dependsOn(f.operation([
    f.dependentOption("list", "List", ["issues", "pulls"]),
    f.dependentOption("review", "Review request", ["pulls"], ["PR"]),
  ], { required: true }), "resource")),
];
f.schema({ fields });
```

`dependsOn` and `operation` set `runtimeExpression: false`, and `resource` does the
same for the parent. In hand-written JSON set it on both selects and list the
allowed `parents` on every option.

In Python use `dependent_option`, `depends_on` and `searchable`. In Rust use
`dependent_option` with parent and alias slices:

```rust
Field::operation(vec![
    dependent_option("list", "List", &["issues", "pulls"], &[]),
    dependent_option("review", "Review request", &["pulls"], &["PR"]),
]).depends_on("resource").searchable().required(true).render()
```

Declare `dependent-choices` in this kind's protocol 0.3.0 `requires`; verify the
packer and fleet support it. Search alone needs no additional permission.
Keep `showIf` for action inputs and manual identifiers available.

- **Search is local.** The editor filters by parent, then matches words in labels,
  values and aliases, without network calls.
- **Changing the parent** keeps a choice valid for both and clears an invalid one.
  It never selects another option, least of all a write. Leave writes unselected
  and require an action-specific confirmation for destructive or irreversible
  actions. An ordinary create or update needs none.
- **Older hosts reject the package**, because they do not know `dependent-choices`.

Test these cases: a shared choice survives a parent change, an invalid one clears,
a direct save with a bad pair is rejected, and packing with an older host fails.

An option takes up to eight aliases of 64 UTF-8 bytes each. Set
`confirmationFor: "operation"` on a confirmation field to clear it when the
operation changes. Check the action and its confirmation again in the guest.

## Worker lookups

### Built-in profiles

Use the [SDK profile examples](https://github.com/wormation/plugin-sdk/blob/v0.7.0/fixtures/lookups.json).
Keep a normal string input,
for example `{"type":"string","name":"branch","label":"Branch","lookup":"branches","lookupParent":"repo"}`.
Declare a preceding string `repo` with `lookup: "repositories"`. Use
`Field::lookup` or `lookup(field, profile, parent)` and the corresponding
`lookup:repositories:repo` and `lookup:branches:branch:repo` requirements
in the protocol 0.3.0 manifest. `labels` and `labelIds` use the same parent.
Forgejo profiles use a saved `forgejoApi` account; the `projects` example
uses an origin-bound HTTP Bearer account and `/api/projects`.

Grant each field separately. The worker resolves the GET, credential and projection.
Test paging and preserve saved values, expressions and manual entry on denial.
Never send a caller-defined endpoint or secret to the picker.

| Profile | Parent | Value |
|---|---|---|
| `repositories` | None | `owner/repo` |
| `branches`, `labels`, `labelIds` | Repository field, declared earlier | Branch name, label name or decimal ID |
| `projects` | None | `id` from `/api/projects` |

These profiles require `http` and `http_credential = true`, and exclude plugin-defined bindings.
Development links support them without grants from Wormation 0.61. Test older hosts with installed packages.

### Scoped GET alternatives (SDK 0.7.0, Wormation 0.67+)

Use protocol 0.3.0 and Wormation 0.67+ on the packer, CI verifier, server,
editor and all workers. Here two bound credential types fill one editable SKU:

```json
{"fields":[
  {"type":"select","name":"operation","label":"Operation","runtimeExpression":false,
   "options":[{"value":"product.get","label":"Get product"}]},
  {"type":"string","name":"scopeCode","label":"Store"},
  {"type":"string","name":"sku","label":"SKU"}],
 "lookups":{
  "shop_product":{"target":"sku","connection":"paas","when":{"operation":["product.get"]},
   "scope":"scopeCode","inherit":"store_code","path":"/rest/{scopeCode}/V1/products",
   "page":{"param":"searchCriteria[currentPage]","size":"searchCriteria[pageSize]"},
   "items":"/items","label":["/name"],"value":"/sku","detail":"/sku"},
  "cloud_product":{"target":"sku","connection":"saas","when":{"operation":["product.get"]},
   "scope":"scopeCode","path":"/V1/products",
   "page":{"param":"searchCriteria[currentPage]","size":"searchCriteria[pageSize]"},
   "items":"/items","label":["/name"],"value":"/sku","detail":"/sku"}}}
```

Declare `http` in the guest. The manifest needs `http`, `choices:shop_product`
and `choices:cloud_product`. Pass each route key to the helper below. The
caller requests `sku`; for MCP supply the matching `lookupVariants` parents.
Each alternative counts toward the limit of 16 lookups per kind, including
built-in profiles. Keep manual SKU entry available without either grant.

- Set `target`, `connection` (bound type ID, or 2 to 16 IDs sharing the route on SDK 0.13.0
  and Wormation 0.78+) and nonempty `when` together. Use option values from earlier selects.
  Routes with the same target and a common connection need disjoint values on at least one shared
  selector. Never mix a plain route and scoped routes on one field.
- Optional `scope` names an earlier string. With one whole `{scopeCode}`
  segment, `inherit` must name a public connection field. Blank inherits
  `store_code`; `/` skips the segment. Without the segment, omit `inherit`:
  a nonblank override disables `cloud_product`. Count selectors and scope
  toward the limit of four distinct parents per route (three on Wormation 0.67).
- For any GET with bracketed parameters use SDK 0.7.0 and Wormation 0.67+.
  Use a base and up to eight nonempty bracketed parts (`A-Z`, `a-z`, `0-9`,
  `_`, `.` or `-`), 64 ASCII bytes total per name. The worker encodes once.
  Across query, search and paging, reject duplicates and nested conflicts
  such as `page` with `page[size]`. Test page two and cross-store rejection.

### Connection-backed GET (Wormation 0.62+)

Use protocol 0.3.0 and Wormation 0.62.0+ throughout. Pick by title and store the ID:

```json
{"fields":[{"name":"project","type":"string","label":"Project"},
           {"name":"id","type":"string","label":"Entry"}],
 "lookups":{"id":{"path":"/projects/{project}/entries","items":"/entries",
   "search":"q","page":{"param":"page","size":"limit"},
   "label":["/title","/slug"],"value":"/id","detail":"/locale"}}}
```

With SDK 0.6.0+, start with the form **without** `lookups` and pass the
object under `lookups.id` as `route`. Keep the returned form for each call:

| Language | Add one lookup |
|---|---|
| Rust (`guest-v3`, `forms`) | `let form = forms::with_lookup(form, "id", route)?;` |
| JavaScript (`@wormation/plugin-sdk/forms` as `f`) | `const checked = f.withLookup(form, "id", route);` |
| Python (`from wormation_plugin_sdk import forms`) | `checked = forms.with_lookup(form, "id", route)` |

Validate large forms in native tests, then serialize once to save descriptor fuel.
For older SDKs check raw JSON with a compatible packer. See the [shared fixtures](https://github.com/wormation/plugin-sdk/blob/v0.10.0/fixtures/declared-lookups.json).

Use `http` in the guest and `http`, `choices:id` in the manifest. Avoid overlapping profiles.
Bind bearer, header, Basic, OAuth 1.0a (0.78+) or OAuth client credentials, or enable `http_credential` for native HTTP.

Each action sends one GET under the saved connection's base URL. Count earlier
literal string/select parents, selectors and optional inputs even when omitted.
Use up to three distinct parents, or four with SDK 0.8.0 and Wormation 0.68+
on the packer, verifier, server, editor and all live workers.
Keep paths relative to the service, starting with `/`. Use `query` for
parameters. Allow at most eight parameter names including search and paging,
256 bytes per path or pointer, 16 lookups including profiles and 32 KiB per form.
For a root array use `items: ""`.
For nested lists use `within: {"match":"/id","field":"project","items":"/entries"}`.
For cursor paging use `page: {"cursor":"after","next":"/next"}`. Pages hold
up to 25 rows. Without paging, narrow the search after 100 matches.

### Public GET (Wormation 0.71+)

Use protocol 0.3.0, an unbound kind and one fixed DNS name from `hosts`.
Use the SDK 0.10.0 lookup helpers or raw JSON on 0.9.0. Request `choices:id` separately; no `http` is needed.

```json
{"fields":[{"name":"id","label":"Entry","type":"string"}],
 "lookups":{"id":{"publicHost":"feeds.example","path":"/entries",
 "items":"/data","mapValues":true,"label":["/title"],"value":"/id"}}}
```
Use `mapValues` only for a top-level keyed object. Omit it for arrays.
One explicit GET uses public HTTPS and filters locally. Omit paging, remote search and connection options.
Default to 2 MiB. Only a public map on a form with `httpBodyMiB: 10` can opt in to `bodyMiB: 10`.
That requires batched `http`. For download-only kinds choose a smaller endpoint or keep manual input.

Review each installed version's routes and projections in **Manage capabilities**.
Development links trust the manifest. Test missing or templated parents,
stale replies, revoked grants, manual IDs and expression mappings. Opening
or saving a draft must issue zero requests. For MCP, check `lookupParents`
and consent to `lookup_plugin_choices`. Omit `credential_id` only for `lookupPublicHost`.

For OAuth authorization code (0.77+), use one required plugin or shared provider binding
with a matching `auth.lookup` path. See `credential-forms.md`. Other shared accounts need manual entry.
Use manual entry for POST, multiple requests, special headers, secret URLs, protected HTTP,
JSON fields and multi-select. Exclude side effects and secret output.

[Lookup reference](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#_look_up_a_value_with_a_saved_connection)
