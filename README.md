# Wormation Agent Skills

Give your coding agent the instructions to build, test and package custom
Wormation nodes. Each [Agent Skill](https://agentskills.io/) is a standalone
directory. Install one or all three in your plugin project.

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
| [wormation-plugin-development](skills/wormation-plugin-development/SKILL.md) | Create a Python node that normalizes email addresses. Preserve other fields and test it with two items. |
| [wormation-plugin-forms](skills/wormation-plugin-forms/SKILL.md) | Show a prefix only in custom mode. Verify the saved node ignores the hidden prefix in standard mode. |
| [wormation-plugin-packaging](skills/wormation-plugin-packaging/SKILL.md) | Build and test a `.wormation-plugin` bundle for one tenant. Explain how to keep the previous version running. |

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
  Development → Linked directories**. Links automatically approve manifest
  capabilities and follow the worker's private-network policy. Rebuild with
  `sh build.sh` to refresh the linked node. Release builds reject links.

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

Prefer a manual install? Copy the desired directories from [skills/](skills/)
into `.agents/skills/` for Codex or OpenCode, or `.claude/skills/` for Claude Code.

## What you need

The skills are instructions, not runtime plugins. No Wormation source checkout
is required. Start from one of the GitHub Template repositories
([plugin-hello-rust](https://github.com/wormation/plugin-hello-rust),
[plugin-hello-javascript](https://github.com/wormation/plugin-hello-javascript) or
[plugin-hello-python](https://github.com/wormation/plugin-hello-python)).
For local checks provide `wormation-server` on PATH or set
`WORMATION_SERVER` to its absolute path. Install the selected language's
build tools as listed in that template repository's README.
You only need a running installation to test tenant upload, the editor and workers.

The standalone [plugin SDK v0.1.1](https://github.com/wormation/plugin-sdk/releases/tag/v0.1.1)
uses `wormation:node@0.2.0`. For a new guest or an SDK upgrade, run the
command for your language and commit the updated dependency and lockfile:

| Registry | Exact SDK pin |
| --- | --- |
| crates.io | `cargo add wormation-plugin-sdk@=0.1.1 --features guest` |
| npm | `npm install --save-exact @wormation/plugin-sdk@0.1.1` |
| PyPI | `uv add wormation-plugin-sdk==0.1.1` |

The SDK and Wormation runtime have independent versions. Check that the packer,
CI verifier, servers and workers support the plugin's manifest and WIT contract.
Standalone credential providers and host-managed plugin tracing need Wormation
**v0.23.0** or later.

## Contributing

Keep each skill useful on its own. Check command syntax against the target
host and run the [sample prompts](evals/evals.json) with and without the skills.
Validate the directory layout and frontmatter with the reference CLI:

```sh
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
