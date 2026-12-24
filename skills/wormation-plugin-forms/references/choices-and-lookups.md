# Searchable, dependent and remote choices

For selects with many options or values from the connected service. Requires
SDK 0.4.0 or later for the helpers, protocol 0.3.0 and Wormation 0.53 or later, except
where noted.

## Pick the smallest option

| Need | Use | Manifest requirement |
|---|---|---|
| Find an option in a long list | `searchable` | None; older editors show a plain select |
| Options that depend on another select | `dependsOn` and `parents` | `dependent-choices` |
| Values from a supported service | `lookup` | `lookup:<profile>:<field>[:<parent>]` |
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

Use the shared `fixtures/lookups.json` form. Keep a normal string input,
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

Lookup kinds need `http` and `http_credential = true` and cannot use a
plugin-defined credential binding. Other profiles are rejected. From
Wormation 0.61 a development link can use lookups without grants. On older hosts
test them with an installed package.

[Lookup reference](https://docs.wormation.com/wormation/latest/marketplace/plugins.html#_look_up_a_value_with_a_saved_connection)
