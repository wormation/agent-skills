# Palette category and icons

Where a node appears and what it looks like. Package icons need Wormation 0.20
or later on the packer, servers and workers.

## Choose a category

Set `category` on each node returned by the guest's `descriptors` function,
not in `manifest.toml`. A package
can expose nodes in different sections without changing their kinds.

**Put service integrations in `Integrations`**, even when they use HTTP.
For example, set `category: "Integrations".into()` in Rust,
`category: "Integrations"` in JavaScript or `category="Integrations"` in Python.

Use the exact spelling and capitalization below. Other labels create separate
sections that follow the built-in categories alphabetically.

| Category | Choose it for | Examples |
| --- | --- | --- |
| `Triggers` | Events that start a workflow | Schedule, incoming webhook |
| `AI` | Model and embedding operations | Classify text, generate embeddings |
| `Flow` | Routing and execution order | Branch, merge, wait |
| `Data` | Transforming or parsing items | Parse CSV, normalize order fields |
| `Network` | Generic protocol operations | Send an HTTP request to any URL |
| `Integrations` | Actions specific to a service | Create a GitLab issue, fetch a Magento order |
| `Utility` | General workflow helpers | Log a message, generate a UUID |

The category controls placement only. Choosing `Triggers` does not make a node a
trigger. After rebuilding and activating the updated plugin, reload the editor
and check each node in the unfiltered palette.

## Add package and node icons

A tenant package can ship up to eight SVG icons. Add
them to `manifest.toml` and choose the package icon:

```toml
icon = "plugin:acme"        # or a built-in name such as "globe"

[icons]
acme = "assets/acme.svg"    # relative to manifest.toml
```

In `descriptors()`, set a node's `icon` to `plugin:acme` for a package icon or
to a built-in Lucide name or `brand:<name>`. Every `plugin:` name must be
declared under `[icons]`, or packing and installation fail. Icon names are
kebab-case, at most 32 characters.

Draw plain vector shapes only: a root `<svg>` with a `viewBox`, and `g`,
`path`, `circle`, `ellipse`, `rect`, `line`, `polyline` and `polygon`. Colours
are `none`, `currentColor` or hex. `script`, `style`, `image`, `use`, `defs`,
gradients, `text` and `url(…)` reject the package; titles, IDs and editor
metadata, for example from Inkscape, are removed. Each icon may have at most 8 KiB of markup. Use
`currentColor` with `fill="none" stroke="currentColor" stroke-width="2"` to
follow the theme, or hex colours to keep a logo's brand colours.

Icons are signed with the manifest. Changing one needs a new package version.

## Make the repository discoverable

Add the topic `wormation-plugin` to the GitHub, GitLab or Forgejo repository and
keep existing topics. Release pipelines are covered by `wormation-plugin-packaging`.

[Icon rules](https://docs.wormation.com/wormation/latest/development/manifest.html#plugin-icons)
