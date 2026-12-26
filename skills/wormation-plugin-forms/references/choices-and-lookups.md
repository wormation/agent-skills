# Searchable, dependent and remote choices

For long selects and values from a connected service. SDK 0.4.0 added
searchable choices, dependent choices and built-in lookup helpers. Dependent
choices and built-in lookups need protocol 0.3.0 and Wormation 0.53+.

## Pick the smallest option

| Need | Use | Manifest requirement |
|---|---|---|
| Find an option in a long list | `searchable` | None; older editors show a plain select |
| Options that depend on another select | `dependsOn` and `parents` | `dependent-choices` |
| Values from a built-in profile | `lookup` | `lookup:<profile>:<field>[:<parent>]` |
| Values from a service GET (0.62+) | `lookups` | `choices:<field>` |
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

## Look up values with a connection

### Built-in profiles

Use the [SDK profile examples](https://github.com/wormation/plugin-sdk/blob/v0.6.0/fixtures/lookups.json).
Keep a normal string input,
for example `{"type":"string","name":"branch","label":"Branch","lookup":"branches","lookupParent":"repo"}`.
Declare a preceding string `repo` with `lookup: "repositories"`. Use
`Field::lookup` or `lookup(field, profile, parent)` and the corresponding
`lookup:repositories:repo` and `lookup:branches:branch:repo` requirements
in the protocol 0.3.0 manifest. `labels` and `labelIds` use the same parent.
Forgejo profiles use a saved `forgejoApi` account; the `projects` example
uses an origin-bound HTTP Bearer account and `/api/projects`.

Require separate per-field grants. The installed host resolves the GET,
credential and projection in a worker. For MCP, obtain fresh consent for
`lookup_plugin_choices`. Keep manual entry available, and preserve
saved values and expression mappings when a lookup is denied. Test
denial, paging, a stale reply after changing the parent and zero calls on
reopen. Never send a caller-defined endpoint or secret to the picker.

| Profile | Parent | Value |
|---|---|---|
| `repositories` | None | `owner/repo` |
| `branches`, `labels`, `labelIds` | Repository field, declared earlier | Branch name, label name or decimal ID |
| `projects` | None | `id` from `/api/projects` |

These profiles need `http` and `http_credential = true` and cannot use a
plugin-defined credential binding. Other profiles are rejected. From
Wormation 0.61 a development link can use these profiles without grants. On older hosts
test them with an installed package.

### Scoped GET alternatives (SDK 0.7.0, Wormation 0.67+)

Give each route a separate key and `choices:<key>` grant. The caller requests
the target field. The host chooses the bound connection and matches preceding
selects. Keep every pair of alternatives disjoint and count each toward the
16-route limit. For example, `choices:shop_product` approves this entry:

```json
{"shop_product":{"target":"sku","connection":"paas","when":{"operation":["product.get"]},
 "scope":"scopeCode","inherit":"store_code","path":"/rest/{scopeCode}/V1/products",
 "page":{"param":"searchCriteria[currentPage]","size":"searchCriteria[pageSize]"},
 "items":"/items","label":["/name"],"value":"/sku","detail":"/sku"}}
```

Declare `scopeCode` as a preceding string and `store_code` as a public
connection field. Blank inherits it. `/` skips the segment. For a service
that prohibits overrides, keep `scope`, omit `inherit` and remove the segment.
Use literal bracketed keys. Check both page two and cross-scope rejection.

### Service-specific GET (Wormation 0.62+)

Use protocol 0.3.0. Check the packer, CI verifier, server, editor and every
worker for Wormation 0.62.0+. Keep an editable string field. For example,
the user selects an entry by title and the draft stores its ID:

```json
{"fields":[{"name":"project","type":"string","label":"Project"},
           {"name":"id","type":"string","label":"Entry"}],
 "lookups":{"id":{"path":"/projects/{project}/entries","items":"/entries",
   "search":"q","page":{"param":"page","size":"limit"},
   "label":["/title","/slug"],"value":"/id","detail":"/locale"}}}
```

With SDK 0.6.0, start with the form **without** the `lookups` entry and pass
the object under `lookups.id` as `route`. Keep the returned form:

| Language | Add one lookup |
|---|---|
| Rust (`guest-v3`, `forms`) | `let form = forms::with_lookup(form, "id", route)?;` |
| JavaScript (`@wormation/plugin-sdk/forms` as `f`) | `const checked = f.withLookup(form, "id", route);` |
| Python (`from wormation_plugin_sdk import forms`) | `checked = forms.with_lookup(form, "id", route)` |

Each call validates the entire form. For a large Rust form, build and compare
the checked form in a native test, then serialize the same schema once in the
guest to conserve descriptor fuel. SDK 0.5.0 users can write the JSON directly
and check with a compatible packer. See the [shared fixtures](https://github.com/wormation/plugin-sdk/blob/v0.6.0/fixtures/declared-lookups.json).

Declare `http` in the guest and include `http` and `choices:id` in the
kind's manifest `requires`. Add a separate `choices:<field>` for each route.
Never put both `lookup` and `lookups` on the same target. Use a bound plugin
bearer, header, Basic or OAuth client credentials account, or set
`http_credential = true` for native HTTP Bearer, Header or Basic.

Each explicit action makes one worker GET under the saved connection's base
URL. Use at most three earlier string/select parents with literal values.
Keep paths relative to the service, starting with `/`. Use `query` for
parameters. Allow at most eight parameter names including search and paging,
256 bytes per path or pointer, 16 lookups including profiles and 32 KiB per form.
For a root array use `items: ""`.
For nested lists use `within: {"match":"/id","field":"project","items":"/entries"}`.
For cursor paging use `page: {"cursor":"after","next":"/next"}`. Pages hold
up to 25 rows. Without paging, narrow the search after 100 matches.

Review each installed version's routes and projections in **Manage capabilities**.
Development links trust the manifest. Test missing or templated parents,
stale replies, revoked grants, manual IDs and expression mappings. Opening
or saving a draft must issue zero requests. For MCP, check `lookupParents`
and consent to `lookup_plugin_choices` before calling it.

Keep manual entry for POST, multiple requests, special headers, secret URLs,
protected HTTP, shared providers, JSON fields and multi-select. Never use a
route with side effects or secret output. Keep the existing five profiles.

[Lookup reference](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#_look_up_a_value_with_a_saved_connection)
