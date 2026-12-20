# RGEnhance Prompt Skills

RGEnhance helps the active agent turn each request into a clear working brief before it answers. It works across subjects and languages. The plugin also includes two prompt skills, an editor and an evaluator, and eight specialized skills for Roblox development.

## Automatic prompt enhancement

With the plugin enabled and its hooks trusted, send a request normally. The agent uses your current message, prior decisions and constraints to identify the intended outcome, deliverable and relevant checks, then gives you the requested result. Use [Prompt Enhance](skills/prompt-enhance/SKILL.md) when you want the revised prompt itself.

Three hooks supply the guidance, each sized to what it has to say:

- **Session start.** When a session starts, resumes, is cleared or is compacted, the [session protocol](hooks/session.json) explains once how to turn each request into a brief.
- **Each message.** The [turn guidance](hooks/submit.json) adds a short reminder alongside your original message. A short single-line follow-up gets a one-line reminder instead. When a message contains error output, a long paste, links or attached files, a matching cue is added, such as finding the first real failure in a log.
- **Each subagent.** The [assignment guidance](hooks/agent.json) keeps a delegated agent to its assigned scope, with an extra cue when its role is exploring, planning, reviewing or testing.

Start a message with `*` to send it without guidance for that turn. Slash commands and messages the host generates itself also pass without guidance.

The hooks do not modify, log, store or send your messages. The hook engine reads the host's hook input only to classify the message as described above, and copies no part of it into the guidance. The hooks start no other agents and call no other model: the active model does the refinement in its own response. Results depend on the model and the context available to it.

### Control the guidance

Set `RGENHANCE_MODE` in the environment that starts Claude Code or Codex.

| Value | Session start | Each message | Subagents |
| --- | --- | --- | --- |
| `full` (default) | Protocol | Reminder and cues | Assignment and role cue |
| `lite` | Nothing | One-line reminder | Assignment only |
| `off` | Nothing | Nothing | Nothing |

For example, `RGENHANCE_MODE=lite claude` starts a lighter session. The modes, the `*` prefix and the adaptation to each message need `node` on the `PATH`. Without `node`, each hook prints its packaged guidance unchanged: the protocol at session start, the reminder on every message and the assignment guidance for subagents.

## Install the plugin

Choose the installation commands for your application. The plugin requires no package installation. Start a new session after installing it.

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

Open `/hooks` in a new session. Check that `SessionStart`, `UserPromptSubmit` and `SubagentStart` appear under `enhance`. In Codex, review and trust all three entries before use. Codex asks again whenever a hook command changes, including after the update to version 4. If the host disables hooks, the individual skills remain available. To stop automatic refinement, set `RGENHANCE_MODE=off`, disable the hooks in the host or disable the plugin.

On Windows, Codex runs the PowerShell form of each hook, and Claude Code runs hook commands in Git Bash when it is installed. Both forms fall back to the packaged guidance when `node` is missing. If the hooks do not run, check that Git for Windows is installed and start a new session.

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
| [Execute or resume a plan](skills/roblox-execute/SKILL.md) and see which work can proceed now and in later batches | `/enhance:roblox-execute` | `$enhance:roblox-execute` |
| [Prepare art prompts](skills/roblox-art-prompt/SKILL.md) and check interface assets | `/enhance:roblox-art-prompt` | `$enhance:roblox-art-prompt` |
| [Build game systems](skills/roblox-game-dev/SKILL.md), 3D assets, animation, combat and effects against current engine APIs | `/enhance:roblox-game-dev` | `$enhance:roblox-game-dev` |
| [Diagnose a bug](skills/roblox-debug/SKILL.md) and verify the fix | `/enhance:roblox-debug` | `$enhance:roblox-debug` |
| [Playtest a change](skills/roblox-playtest/SKILL.md) across clients and devices, including a live Studio session | `/enhance:roblox-playtest` | `$enhance:roblox-playtest` |
| [Review a change](skills/roblox-review/SKILL.md), including AI-written code, or evaluate feedback against the brief | `/enhance:roblox-review` | `$enhance:roblox-review` |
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
| [lint_prompt.mjs](skills/prompt-enhance/scripts/lint_prompt.mjs) | Flag [common prompt defects](skills/prompt-enhance/references/lint.md) such as placeholders, conflicting rules, shouted emphasis and secrets. |
| [grade.mjs](skills/prompt-eval/scripts/grade.mjs) | Grade [prompt test results](skills/prompt-eval/references/suite-format.md) against their checks and compare two versions case by case. |
| [check_plan.mjs](skills/roblox-execute/scripts/check_plan.mjs) | Check [task dependencies](skills/roblox-execute/references/plan-format.md), shared write targets and evidence for a build, and group the remaining work into batches. |
| [ObserveUntil.luau](skills/roblox-playtest/scripts/ObserveUntil.luau) | Observe a state change until it matches, times out or is cancelled. |
| [build_pack.mjs](skills/roblox-art-prompt/scripts/build_pack.mjs) | Turn a [structured brief](skills/roblox-art-prompt/references/packs.md) into a set of image prompts with exclusions, reference roles and lettering warnings. |
| [alpha_audit.mjs](skills/roblox-art-prompt/scripts/alpha_audit.mjs) | Measure canvas size, visible bounds and transparency in PNG files, with [surface checks](skills/roblox-art-prompt/references/audit.md) for fringes, slicing, circle masks and tiling. |
| [blender_audit.py](skills/roblox-game-dev/scripts/blender_audit.py) | Inspect meshes, topology, skin weights, rigs and timing inside the 3D editor. |
| [comp_audit.jsx](skills/roblox-game-dev/scripts/comp_audit.jsx) | Report composition timing, markers, layer properties and frame-rate mismatches. |
| [ActionClock.luau](skills/roblox-game-dev/scripts/ActionClock.luau) | Schedule and cancel events during a gameplay action. |
| [Trace.luau](skills/roblox-debug/scripts/Trace.luau) | Keep a bounded, ordered record of one operation across stages while debugging. |

The `.mjs` tools use `node` 22 or later with no additional packages. Editor scripts run inside their respective applications. Installing the plugin does not upload assets, purchase items, or publish a game.

[Design and verification](docs/design.md) · [License](LICENSE)
