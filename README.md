# RGEnhance Prompt Skills

RGEnhance helps the active agent clarify each request before answering. It works across subjects and languages. The plugin also includes a general prompt editor and eight specialized skills for Roblox development.

## Automatic prompt enhancement

With the plugin enabled and its hooks trusted, send a request normally. The agent uses your current message, prior decisions and constraints to identify the intended outcome, deliverable and relevant checks. It gives you the requested result by default. Use [Prompt Enhance](skills/prompt-enhance/SKILL.md) when you want the revised prompt itself.

The [submission hook](hooks/submit.json) adds guidance alongside your original message. The [subagent hook](hooks/agent.json) applies the same principle to the subagent's assigned scope at startup. The hooks read only bundled instructions. They do not log prompts, modify messages, start other agents or call another model. The active model performs the refinement in its own response. Results depend on the model and the context available to it.

## Install the plugin

Choose the installation commands for your application. The plugin requires no additional runtime or package installation. Start a new session after installing it.

### `claude`

```sh
claude plugin install enhance --marketplace RidTheWann/RGEnhance-Prompt-Skills
```

### `codex`

```sh
codex plugin marketplace add RidTheWann/RGEnhance-Prompt-Skills
codex plugin add enhance@enhance-prompt-skills
```

### Activate the hooks

Open `/hooks` in a new session. Check that `UserPromptSubmit` and `SubagentStart` appear under `enhance`. In Codex, review and trust both entries before use. An updated hook may require another review. If the host disables hooks, the individual skills remain available. Disable the hooks in the host or disable the plugin to stop automatic refinement.

### Update an existing installation

Refresh the marketplace and update the plugin for your application. Restart the session and check hook trust again.

```sh
claude plugin marketplace update enhance-prompt-skills
claude plugin update enhance@enhance-prompt-skills
```

```sh
codex plugin marketplace upgrade enhance-prompt-skills
codex plugin add enhance@enhance-prompt-skills
```

To install the full plugin from an extracted archive, open the extracted root in a terminal and replace `RidTheWann/RGEnhance-Prompt-Skills` in the install command with `./`. Keep that folder available for future updates.

## Choose a skill

Start with the task you want to complete. You can use any skill without running the others first.

| Task | `/` commands | `$` commands |
| --- | --- | --- |
| [Refine a prompt](skills/prompt-enhance/SKILL.md) for any subject and return the rewritten text | `/enhance:prompt-enhance` | `$enhance:prompt-enhance` |
| [Evaluate prompts](skills/prompt-eval/SKILL.md) with test cases, A/B comparison and a regression report | `/enhance:prompt-eval` | `$enhance:prompt-eval` |
| [Plan a feature](skills/roblox-plan/SKILL.md) and define what players should experience | `/enhance:roblox-plan` | `$enhance:roblox-plan` |
| [Execute or resume a plan](skills/roblox-execute/SKILL.md) and check which work can proceed | `/enhance:roblox-execute` | `$enhance:roblox-execute` |
| [Prepare art prompts](skills/roblox-art-prompt/SKILL.md) and check interface assets | `/enhance:roblox-art-prompt` | `$enhance:roblox-art-prompt` |
| [Build game systems](skills/roblox-game-dev/SKILL.md), 3D assets, animation, combat, and effects | `/enhance:roblox-game-dev` | `$enhance:roblox-game-dev` |
| [Diagnose a bug](skills/roblox-debug/SKILL.md) and verify the fix | `/enhance:roblox-debug` | `$enhance:roblox-debug` |
| [Playtest a change](skills/roblox-playtest/SKILL.md) across clients and devices | `/enhance:roblox-playtest` | `$enhance:roblox-playtest` |
| [Review a change](skills/roblox-review/SKILL.md) or evaluate feedback against the brief | `/enhance:roblox-review` | `$enhance:roblox-review` |
| [Prepare a release](skills/roblox-release/SKILL.md), assess rollback safety or hand off a build | `/enhance:roblox-release` | `$enhance:roblox-release` |

## Install editable copies offline

Use this option if you want to edit the skill files directly. These installers copy skills only. For automatic enhancement, use the full plugin installation above. Choose one installation method per application to avoid duplicate commands. Local copies use the skill names without the `enhance:` prefix.

Extract the repository archive, open the extracted folder in a terminal, and run **one** installer.

| Available environment | Command |
| --- | --- |
| Shell with `.ps1` support, version 5.1 or later | `.\install.ps1` |
| `node` version 22 or later | `node install.mjs` |

Both installers copy all listed skills into your home directory for both applications by default. Use the following options to narrow the installation.

| Scope | `install.ps1` | `install.mjs` |
| --- | --- | --- |
| One application | `-Client` followed by `codex` or `claude` | Pass `codex` or `claude` as the first argument |
| One project | `-Project` followed by an existing directory | `--project` followed by an existing directory |
| One skill | `-Skill` followed by the skill folder name | `--skill` followed by the skill folder name |

To inspect editable copies without changing files, use `.\install.ps1 -Check` or `node install.mjs --check`. The same scope options apply. A successful check confirms that all selected copies match. Missing or modified copies produce an exit code of 1. This check covers editable copies only.

The installers check every destination before copying files. They skip identical copies and stop if a local copy differs. To update a modified skill, move it outside the skills directory first, then reinstall and reapply any edits you want to keep.

If scripts are disabled, copy the desired folders from [skills](skills) into `.agents/skills/` or `.claude/skills/` under your home or project directory. Keep each folder intact. To uninstall a local copy, move its folder out of the installation directory.

## Optional tools

| Tool | Purpose |
| --- | --- |
| [check_plan.mjs](skills/roblox-execute/scripts/check_plan.mjs) | Check [task dependencies](skills/roblox-execute/references/plan-format.md), shared write targets and evidence for a build. |
| [ObserveUntil.luau](skills/roblox-playtest/scripts/ObserveUntil.luau) | Observe a state change until it matches, times out or is cancelled. |
| [build_pack.mjs](skills/roblox-art-prompt/scripts/build_pack.mjs) | Turn a [structured brief](skills/roblox-art-prompt/references/packs.md) into a set of image prompts. |
| [alpha_audit.mjs](skills/roblox-art-prompt/scripts/alpha_audit.mjs) | Measure canvas size, visible bounds, and transparency in PNG files. |
| [blender_audit.py](skills/roblox-game-dev/scripts/blender_audit.py) | Inspect meshes, rigs, and timing inside the 3D editor. |
| [comp_audit.jsx](skills/roblox-game-dev/scripts/comp_audit.jsx) | Report composition timing, markers, and layer properties. |
| [ActionClock.luau](skills/roblox-game-dev/scripts/ActionClock.luau) | Schedule and cancel events during a gameplay action. |

The `.mjs` tools use `node` 22 or later with no additional packages. Editor scripts run inside their respective applications. Installing the plugin does not upload assets, purchase items, or publish a game.

[Design and verification](docs/design.md) · [License](LICENSE)
