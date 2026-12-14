# Wormation Agent Skills

Give your coding agent the instructions to build, test and package custom
Wormation nodes. Each [Agent Skill](https://agentskills.io/) is a standalone
directory. Install one or all three in your plugin project.

[Wormation docs](https://docs.wormation.com/) · [Plugin guide](https://docs.wormation.com/wormation/latest/plugins.html) · [Rust, JavaScript and Python starters](https://github.com/wormation/plugin-starters)

| Skill | Example request |
|---|---|
| [wormation-plugin-development](skills/wormation-plugin-development/SKILL.md) | Create a Python node that normalizes email addresses. Preserve other fields and test it with two items. |
| [wormation-plugin-forms](skills/wormation-plugin-forms/SKILL.md) | Show a prefix only in custom mode. Verify the saved node ignores the hidden prefix in standard mode. |
| [wormation-plugin-packaging](skills/wormation-plugin-packaging/SKILL.md) | Build and test a `.wormation-plugin` bundle for one tenant. Explain how to keep the previous version running. |

## Install

From your project root, choose the skill directory supported by your agent.
Use `.agents/skills` for Codex or OpenCode, or `.claude/skills` for Claude Code.
The example keeps the clone outside your project and skips existing skills.

```sh
git clone https://github.com/wormation/agent-skills.git ../agent-skills
dest=.agents/skills
mkdir -p "$dest"
for skill in ../agent-skills/skills/wormation-plugin-*; do
  if [ ! -e "$dest/${skill##*/}" ]; then
    cp -R "$skill" "$dest/"
  fi
done
```

If you already cloned the repository, skip the first command. For one skill,
copy just its directory. Start a new agent session in the project and ask one
of the example questions above. For updates, pull the checkout and review
differences before replacing local copies.

## What you need

The skills are instructions, not runtime plugins. No Wormation source checkout
is required. To generate a node, clone `wormation/plugin-starters` alongside
your project. For local checks provide `wormation-server` on PATH or set
`WORMATION_SERVER` to its absolute path. Install the selected language's
[build tools](https://github.com/wormation/plugin-starters#1-choose-a-language).
You only need a running installation to test tenant upload, the editor and workers.

The examples target Wormation 0.15.0 and WIT `rustmation:node@0.2.0`.
Check the target SDK and manifest before using a different version.

## Contributing

Keep each skill useful on its own. Check command syntax against the target
host and run the [sample prompts](evals/evals.json) with and without the skills.
Validate the directory layout and frontmatter with the reference CLI:

```sh
for skill in skills/*; do
  uvx --from skills-ref==0.1.1 agentskills validate "$skill" || exit 1
done
```

MIT licensed. See [LICENSE](LICENSE).
