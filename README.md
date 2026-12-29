# Wormation Agent Skills

Give your coding agent the instructions to build, test and package custom
Wormation nodes. Each [Agent Skill](https://agentskills.io/) is a standalone
directory with a short workflow and reference files that your agent opens only
when a task needs them. Install one or all three in your plugin project.

[Wormation docs](https://docs.wormation.com/) · [Plugin guide](https://docs.wormation.com/wormation/latest/plugins.html) · Hello World templates: [Rust](https://github.com/wormation/plugin-hello-rust), [JavaScript](https://github.com/wormation/plugin-hello-javascript), [Python](https://github.com/wormation/plugin-hello-python)

## Quick install

### Claude Code marketplace

Install all three skills as one Claude Code plugin. Run this inside Claude Code
2.1.275 or later:

```text
/plugin install plugin-tools --marketplace wormation/agent-skills
```

Alternatively, add the marketplace first, then install the plugin:

```text
/plugin marketplace add wormation/agent-skills
/plugin install plugin-tools@wormation
```

Run `/reload-plugins` or start a new session. Claude can select a skill based
on your request, or you can invoke one directly:

```text
/plugin-tools:wormation-plugin-development Create a Python node that normalizes email addresses.
/plugin-tools:wormation-plugin-forms Add a prefix field that appears only in custom mode.
/plugin-tools:wormation-plugin-packaging Build and test a tenant package.
```

To update from your terminal, run `claude plugin marketplace update wormation`
followed by `claude plugin update plugin-tools@wormation`. Use one installation method per
agent to avoid duplicate skills.

### Individual skills and other agents

From your plugin project root, run this command with Node.js and npm installed:

```sh
npx skills add wormation/agent-skills
```

Choose the skills and coding agents you want when prompted. Select **Project**
for this repository or **Global** to use the skills across projects. Start a
new agent session and try one of the prompts below.

## Available skills

| Skill | Example request |
|---|---|
| [wormation-plugin-development](skills/wormation-plugin-development/SKILL.md) | Upgrade my Rust plugin to SDK 0.7.0 and keep it working on Wormation 0.27. |
| [wormation-plugin-forms](skills/wormation-plugin-forms/SKILL.md) | Let users find a product by name and save its SKU using the selected connection and store. |
| [wormation-plugin-packaging](skills/wormation-plugin-packaging/SKILL.md) | Verify the generated credential bindings, pack a provider and its consumer, and check the compiled protocol. |

**Choose credentials before configuring the node.** For a node with a
credential binding, the editor shows one connection picker first, followed by
Resource, Operation, required inputs and optional settings. Declare the binding
in the manifest and leave `credential` out of the guest's `fields` array.

**Design a plugin form.** Start with [field types and widgets](skills/wormation-plugin-forms/references/fields.md)
and [conditional fields](skills/wormation-plugin-forms/references/conditional-fields.md).
The following examples require Wormation 0.77.0+ on the packer, CI verifier,
server, editor and all workers. Release action v1.22.0 packs with 0.78.0:

| What your plugin needs | Example |
|---|---|
| Load destination columns and match records for upserts | [Column mapping](skills/wormation-plugin-forms/references/column-mapping.md) |
| Compare columns with values from each input item | [Column filters](skills/wormation-plugin-forms/references/column-filters.md) |
| Keep paging and formatting controls under **Add option** | [Optional settings](skills/wormation-plugin-forms/references/optional-settings.md) |
| Let users choose OAuth access and look up IDs | [Manifest, form and permission checks](skills/wormation-plugin-development/references/oauth-permissions.md) |

**Look up public IDs without a connection.** On Wormation 0.71.0+ an
unbound node can offer a [public GET picker](skills/wormation-plugin-forms/references/choices-and-lookups.md#public-get-wormation-071).
Approve the fixed host and each `choices:<field>` separately. A download
node can keep its existing workflow capabilities. Pin both CI and the release
workflow to [plugin-release-action v1.22.0](https://github.com/wormation/plugin-release-action/commit/27380dc8b9c828b758380b9efeb2ce707b4b221e)
for the Wormation 0.78.0 packer and independent verifier.

**Return API data directly.** Follow HTTP Request v2 for new HTTP integrations:
an order is one item with `{{ $json.id }}`, and a top-level list of orders
produces one item per order. The guest [maps the response to items](skills/wormation-plugin-development/SKILL.md#return-http-responses-as-items).
Reserve the `{status, headers, body}` wrapper for an explicit full-response
option. Changing an existing default requires a versioned migration.

## Operator handoff

The skills work locally on plugin code, forms and release artifacts. Deployment
is a separate operator task. See the [installation reference](https://docs.wormation.com/wormation/latest/plugins.html#plugin-manifest).

- **One tenant:** Upload the `.wormation-plugin` under **Admin settings →
  Plugins → Upload package**. Review the requested hosts and credential types
  under **Manage capabilities** and enable the node package. For a standalone
  credential provider, review **Manage credential types** first, leave the
  provider disabled and authorize each consumer separately.
- **All tenants:** Directory deployment uses the `.wasm` component in
  `WORMATION_PLUGIN_DIR` on the server and every worker. Restart those processes
  to load it.
- **Upgrade:** Keep the previous version enabled for pinned flows and runs.
  Try the new version in a draft, restore its configuration and connections,
  and verify the saved node before publishing.
- **Local development:** A trusted development server built with
  `plugin-dev-links` and `WORMATION_PLUGIN_DEV_LINKS=true` supports **Plugins →
  Development → Linked directories**. From Wormation 0.61, a linked project
  can use every capability supported by that host and receives the access its manifest declares without
  a review, so link only projects you trust. Older releases reject file transfers,
  lookups, protected requests and shared providers. Execution metadata for
  automatic review links requires 0.73.0+.
  Private addresses follow the tenant network allowlist for workflow requests.
  Public lookups always reject private destinations.
  Rebuild with `sh build.sh` to refresh the linked node. Release builds do not
  support links.

## `npx skills` installation options

Install all three skills for OpenCode in the current project without prompts:

```sh
npx skills add wormation/agent-skills --project --skill '*' --agent opencode --yes
```

Replace `opencode` with `claude-code` or `codex` to target another agent.
Replace `--project` with `--global` for a user-wide installation.

```sh
# Preview available skills without installing anything
npx skills add wormation/agent-skills --list

# Install only the packaging skill
npx skills add wormation/agent-skills --skill wormation-plugin-packaging

# Check installed skills
npx skills list

# Update only this project's Wormation skills
npx skills update --project --source wormation/agent-skills
```

Prefer a manual install? Copy the complete skill directories from [skills/](skills/),
including `references/`, `scripts/` and `assets/`, into `.agents/skills/` for Codex or OpenCode, or `.claude/skills/` for Claude Code.

## What you need

The skills are instructions, not runtime plugins. No Wormation source checkout
is required. For an API integration the development skill creates a tested starter
in Rust, JavaScript or Python and runs it against scripted API replies with
`plugin_lab.py`, which needs [uv](https://docs.astral.sh/uv/). For offline
transforms start from one of the GitHub Template repositories
([plugin-hello-rust](https://github.com/wormation/plugin-hello-rust),
[plugin-hello-javascript](https://github.com/wormation/plugin-hello-javascript) or
[plugin-hello-python](https://github.com/wormation/plugin-hello-python)).
For local checks provide `wormation-server` on PATH or set
`WORMATION_SERVER` to its absolute path. Install the selected language's
build tools as listed in that template repository's README.
You only need a running installation to test tenant upload, the editor and workers.

## Use SDK 0.13.0

[SDK 0.13.0](https://github.com/wormation/plugin-sdk/releases/tag/v0.13.0)
adds [OAuth 1.0a connections](skills/wormation-plugin-development/references/oauth1.md)
and scoped lookups that serve several connection types. The worker signs each
request, so the plugin never sees the secrets. Upgrade the packer, CI verifier,
server, editor and all workers to Wormation 0.78.0+ before using either.

[SDK 0.12.0](https://github.com/wormation/plugin-sdk/releases/tag/v0.12.0)
validates [column mapping lookups](skills/wormation-plugin-forms/references/column-mapping.md)
and the `a1Header` parameter in the Rust, JavaScript and Python form helpers.
Upgrade the packer, CI verifier, server, editor and all workers to Wormation
0.77.0+ before using them.

[SDK 0.11.0](https://github.com/wormation/plugin-sdk/releases/tag/v0.11.0)
adds [execution metadata](skills/wormation-plugin-development/references/protocol-0.3.md)
for protocol 0.3.0. Plugins can read the public Admin UI origin, run time zone
and manual-run flag. Upgrade the packer, independent verifier, server, editor
and all workers to Wormation 0.73.0+. Replace signed message waits and plugin
approval callbacks with a review link followed by the built-in Approval node.

[SDK 0.10.0](https://github.com/wormation/plugin-sdk/releases/tag/v0.10.0)
validates public lookups in the Rust, JavaScript and Python form helpers.
Use protocol 0.3.0 and upgrade the packer, CI verifier, server, editor and
all workers to Wormation 0.71.0+ before installing a plugin with public lookups.

[SDK 0.9.0](https://github.com/wormation/plugin-sdk/tree/v0.9.0) accepts
`token_path` for OAuth client credentials. Use it for self-hosted services that
issue their own tokens. Upgrade the packer, CI verifier, server and all workers
to Wormation 0.70.0+ first.

[SDK 0.8.0](https://github.com/wormation/plugin-sdk/tree/v0.8.0) supports
four distinct earlier fields for one lookup. For example, a review comment
can depend on the owner, repository, pull request number and review ID.
Upgrade the packer, CI verifier, server, editor and all workers to Wormation
0.68.0+ before using a fourth parent, even if the field is optional.

[SDK 0.7.0](https://github.com/wormation/plugin-sdk/tree/v0.7.0) adds
[scoped lookups](skills/wormation-plugin-forms/references/choices-and-lookups.md)
and bracketed paging parameters in Rust, JavaScript and Python. The selected
connection, operation and store determine which records users can choose.
Both features require protocol 0.3.0 and Wormation 0.67.0+ on the packer,
CI verifier, server, editor and all workers. Installed plugins need separate
approval for each `choices:<key>` route. Keep manual IDs available.
For GitHub builds, see the [pinned workflow](skills/wormation-plugin-packaging/references/publishing.md#github).

SDK 0.6.0 introduced service GET lookups keyed by field (Wormation 0.62.0+).
SDK 0.5.0 added a Rust helper for callback triggers (Wormation 0.61.0+).
SDK 0.4.0 added searchable and dependent choices and optional worker lookups. Use Wormation
0.53.0 or later for these features, protected HTTP and new upload formats. **Upgrading
the SDK leaves the plugin protocol unchanged.** Both WIT contracts match
SDK 0.2.0. You can adopt one field at a time alongside existing JSON and TOML.

For a new default guest, run the command for your language and commit the
dependency and lockfile together:

| Registry | Exact SDK pin |
| --- | --- |
| crates.io | `cargo add wormation-plugin-sdk@=0.13.0 --features guest,forms` |
| npm | `npm install --save-exact @wormation/plugin-sdk@0.13.0` |
| PyPI | `uv add wormation-plugin-sdk==0.13.0` |

For an existing plugin, keep its guest bindings and WIT world:

| World | Compiled export | Manifest | Wormation |
|---|---|---|---|
| `plugin` (default) | `wormation:node/node@0.2.0` | Omit `protocol` and `execution` | 0.26+ |
| `plugin-v3` (opt-in) | `wormation:node/node@0.3.0` | `protocol = "0.3.0"` and matching execution policy per kind | 0.28+ with the protocol enabled |

Use `guest-v3,forms` for Rust plugins already on `plugin-v3`. Both worlds
use the same [form builders](skills/wormation-plugin-forms/references/examples.md).
Generate `connection` or `provider` fragments in the build script. Rebuild,
check `wasm-tools component wit plugin.wasm`, and run `plugin pack` against
the complete manifest. Tenant approval and credential testing are separate
steps. Keep previously installed versions available to pinned flows.

## Contributing

Keep each skill useful on its own: never link from one skill to another. Put
the workflow and safety rules in `SKILL.md`, and details in `references/` with the
condition for reading them. `requirements.md` is stored twice; edit one copy and
copy it to the other skill. Check command syntax against the target
host and run the [sample prompts](evals/evals.json) with and without the skills.
Validate links, limits, directory layout and frontmatter:

```sh
python3 scripts/check.py
uv run scripts/test_lookups.py
for skill in skills/*; do
  uvx --from skills-ref==0.1.1 agentskills validate "$skill" || exit 1
done
```

The Claude Code marketplace and `npx skills` share the same `skills/` directory.
When releasing changed skills, bump `version` in `.claude-plugin/plugin.json`
and validate both manifests:

```sh
claude plugin validate --strict .claude-plugin/marketplace.json
claude plugin validate --strict .claude-plugin/plugin.json
```

MIT licensed. See [LICENSE](LICENSE).
