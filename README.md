# Enhance Prompt Skills

Six skills for planning, building, and testing Roblox games. Each skill works independently and uses the rules, assets, and conventions in your project.

## Install the plugin

Choose the installation commands for your application. The plugin requires no additional runtime or package installation. Start a new session after installing it.

### `claude`

```sh
claude plugin install enhance --marketplace RidTheWann/Enhance-Prompt-Skills
```

### `codex`

```sh
codex plugin marketplace add RidTheWann/Enhance-Prompt-Skills
codex plugin add enhance@enhance-prompt-skills
```

## Choose a skill

Start with the task you want to complete. You can use any skill without running the others first.

| Task | `/` commands | `$` commands |
| --- | --- | --- |
| [Plan a feature](skills/roblox-plan/SKILL.md) and define what players should experience | `/enhance:roblox-plan` | `$enhance:roblox-plan` |
| [Prepare art prompts](skills/roblox-art-prompt/SKILL.md) and check interface assets | `/enhance:roblox-art-prompt` | `$enhance:roblox-art-prompt` |
| [Build game systems](skills/roblox-game-dev/SKILL.md), 3D assets, animation, combat, and effects | `/enhance:roblox-game-dev` | `$enhance:roblox-game-dev` |
| [Diagnose a bug](skills/roblox-debug/SKILL.md) and verify the fix | `/enhance:roblox-debug` | `$enhance:roblox-debug` |
| [Playtest a change](skills/roblox-playtest/SKILL.md) across clients and devices | `/enhance:roblox-playtest` | `$enhance:roblox-playtest` |
| [Review a change](skills/roblox-review/SKILL.md) against the brief and assess release risks | `/enhance:roblox-review` | `$enhance:roblox-review` |

## Install editable copies offline

Use this option if you want to edit the skill files directly. Choose one installation method per application to avoid duplicate commands. Local copies use the skill names without the `enhance:` prefix.

Extract the repository archive, open the extracted folder in a terminal, and run **one** installer.

| Available environment | Command |
| --- | --- |
| Shell with `.ps1` support, version 5.1 or later | `.\install.ps1` |
| `node` version 22 or later | `node install.mjs` |

Both installers copy all six skills into your home directory for both applications by default. Use the following options to narrow the installation.

| Scope | `install.ps1` | `install.mjs` |
| --- | --- | --- |
| One application | `-Client` followed by `codex` or `claude` | Pass `codex` or `claude` as the first argument |
| One project | `-Project` followed by an existing directory | `--project` followed by an existing directory |
| One skill | `-Skill` followed by the skill folder name | `--skill` followed by the skill folder name |

The installers check every destination before copying files. They skip identical copies and stop if a local copy differs. To update a modified skill, move it outside the skills directory first, then reinstall and reapply any edits you want to keep.

If scripts are disabled, copy the desired folders from [skills](skills) into `.agents/skills/` or `.claude/skills/` under your home or project directory. Keep each folder intact. To uninstall a local copy, move its folder out of the installation directory.

## Optional tools

| Tool | Purpose |
| --- | --- |
| [build_pack.mjs](skills/roblox-art-prompt/scripts/build_pack.mjs) | Turn a [structured brief](skills/roblox-art-prompt/references/packs.md) into a set of image prompts. |
| [alpha_audit.mjs](skills/roblox-art-prompt/scripts/alpha_audit.mjs) | Measure canvas size, visible bounds, and transparency in PNG files. |
| [blender_audit.py](skills/roblox-game-dev/scripts/blender_audit.py) | Inspect meshes, rigs, and timing inside the 3D editor. |
| [comp_audit.jsx](skills/roblox-game-dev/scripts/comp_audit.jsx) | Report composition timing, markers, and layer properties. |
| [ActionClock.luau](skills/roblox-game-dev/scripts/ActionClock.luau) | Schedule and cancel events during a gameplay action. |

The `.mjs` tools use `node` 22 or later with no additional packages. Editor scripts run inside their respective applications. Installing the plugin does not upload assets, purchase items, or publish a game.

[Design and verification](docs/design.md) · [License](LICENSE)
