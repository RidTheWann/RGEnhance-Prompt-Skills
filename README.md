# RGEnhance Prompt Skills

RGEnhance makes the active agent understand every message in depth and then do the work. You write the way you always do. The improving happens in the agent's own reasoning, and the reply is the finished result, not a better prompt for you to send again. It works across subjects and languages. The plugin also includes two prompt skills, an enhancer and an evaluator, and nine specialized skills for Roblox development.

## Automatic prompt enhancement

With the plugin enabled and its hooks trusted, send a request normally. The agent settles the result you want, what the conversation and files already answer, the choices an expert would make where your message leaves them open, your limits, and what would make you send the result back. Then it does the work, checks it against all of that and replies with the result.

Four hooks carry this through a session, each sized to what it has to say:

- **Session start.** When a session starts, resumes, is cleared or is compacted, the [session protocol](hooks/session.json) explains once how a message is worked and what counts as a result.
- **Each message.** The [turn guidance](hooks/submit.json) goes alongside your original message, with [cues](hooks/cues.json) chosen for that message:
  - the kind of work: build, improve, edit, fix, diagnose, explain, write, find ideas, review, plan, research, transform or operate;
  - the subject, when people will look at the result or when it is Roblox work;
  - what you state: a correction, a list of requirements, explicit limits or a high standard;
  - what you include: error output, a long paste, links or attached files.

  A short follow-up such as "continue" gets a short reminder instead.
- **Each subagent.** The [assignment guidance](hooks/agent.json) keeps a delegated agent to its assigned scope, with an extra cue when its role is exploring, planning, reviewing or testing.
- **End of the turn.** When you asked for work and the reply only hands your request back as a prompt, the agent is told once to carry it out, in the same turn.

### Work or prompt text

You get prompt text only when you ask for it.

| You write | You get |
| --- | --- |
| "Build a login page" | The login page |
| `/enhance:prompt-enhance` followed by "build a login page" | The login page, worked out with the [depth guide](skills/prompt-enhance/references/depth.md) for that kind of work |
| "Enhance my prompt: build a login page" | The login page, and one closing line with the improved wording |
| "Improve this prompt, then run it: ..." | The result of the improved prompt |
| "Improve this prompt: ..." or "Write a prompt for ..." | The finished prompt, with the task inside it left undone |
| `/enhance:prompt-enhance` followed by a role such as "You are a support agent for ..." or a template with blanks | That prompt, improved |
| "Not a prompt, do it" or "Why do I get a prompt back?" | The work for the request that is still open |

Start a message with `*` to send it without guidance for that turn. Slash commands that do not belong to this plugin and messages the host generates itself also pass without guidance.

### What the hooks read and keep

The hooks do not change, log or send your messages. The hook engine reads the host's hook input only to classify the message as described above, and copies no part of it into the guidance. It recognizes English and Indonesian wording; a message in another language gets the turn guidance with fewer cues.

For the check at the end of the turn, the engine keeps one small file per session in the plugin's own data folder. The file has a hashed name and holds a few labels: whether you asked for work or for prompt text, the kind of work, which text it is about, such as a caption or an email, and the id of the turn. The labels are words from fixed lists, and nothing else you wrote is kept. Files older than 30 days are removed when a session starts.

The hooks start no other agents and call no other model: the active model does the refinement in its own response. A reply that is sent back to work uses the same model for a longer turn. Results depend on the model and the context available to it.

### Control the guidance

Set `RGENHANCE_MODE` in the environment that starts Claude Code or Codex.

| Value | Session start | Each message | Subagents | End of the turn |
| --- | --- | --- | --- | --- |
| `full` (default) | Protocol | Guidance and cues | Assignment and role cue | Check |
| `lite` | Nothing | Short reminder | Assignment only | Check |
| `off` | Nothing | Nothing | Nothing | Nothing |

For example, `RGENHANCE_MODE=lite claude` starts a lighter session. The modes, the `*` prefix, the adaptation to each message and the check at the end of the turn need `node` on the `PATH`. Without `node`, the first three hooks print their packaged guidance unchanged: the protocol at session start, the turn guidance on every message and the assignment guidance for subagents.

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

Open `/hooks` in a new session. Check that `SessionStart`, `UserPromptSubmit`, `SubagentStart` and `Stop` appear under `enhance`. In Codex, review and trust all four entries before use. Codex asks again whenever a hook changes, including after the update to version 5, which adds the `Stop` entry. If the host disables hooks, the individual skills remain available. To stop automatic refinement, set `RGENHANCE_MODE=off`, disable the hooks in the host or disable the plugin.

On Windows, Codex and Copilot CLI each run their own PowerShell form of each hook, and Claude Code runs hook commands in Git Bash when it is installed. All forms fall back to the packaged guidance when `node` is missing or fails. If the hooks do not run, check that Git for Windows is installed and start a new session.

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
| [Enhance a request](skills/prompt-enhance/SKILL.md) and get the finished work, or refine a prompt and get its text | `/enhance:prompt-enhance` | `$enhance:prompt-enhance` |
| [Evaluate prompts](skills/prompt-eval/SKILL.md) with test cases, A/B comparison and a regression report | `/enhance:prompt-eval` | `$enhance:prompt-eval` |
| [Plan a feature](skills/roblox-plan/SKILL.md) and define what players should experience | `/enhance:roblox-plan` | `$enhance:roblox-plan` |
| [Execute or resume a plan](skills/roblox-execute/SKILL.md) and see which work can proceed now and in later batches | `/enhance:roblox-execute` | `$enhance:roblox-execute` |
| [Create game art](skills/roblox-art-prompt/SKILL.md) with a connected image tool or prepare prompts for one, and check interface assets | `/enhance:roblox-art-prompt` | `$enhance:roblox-art-prompt` |
| [Build game systems](skills/roblox-game-dev/SKILL.md), 3D assets, animation, combat and effects against current engine APIs | `/enhance:roblox-game-dev` | `$enhance:roblox-game-dev` |
| [Make combat effects](skills/roblox-vfx/SKILL.md) from a reference, 113 painted textures, 35 flipbooks and nine ready ultimates that each have their own shape, port Unreal looks, and test picture and motion | `/enhance:roblox-vfx` | `$enhance:roblox-vfx` |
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
| [study_reference.py](skills/roblox-vfx/scripts/study_reference.py) | Measure tone and rhythm in a [reference video](skills/roblox-vfx/references/study.md) and write limits for the check below. |
| [check_kit.py](skills/roblox-vfx/scripts/check_kit.py) | Run [picture and motion tests](skills/roblox-vfx/references/checks.md) on a rendered effect. |
| [compare_kits.py](skills/roblox-vfx/scripts/compare_kits.py) | Find moves that are the same picture in another colour. |
| [compare_reference.py](skills/roblox-vfx/scripts/compare_reference.py) | Put a reference and your effect side by side, lined up on the hit. |
| [bake_materials.py](skills/roblox-vfx/scripts/bake_materials.py) | Rebuild [Unreal-style effect materials](skills/roblox-vfx/references/port.md) in Blender and bake them to frames. |
| [draw_flipbooks.py](skills/roblox-vfx/scripts/draw_flipbooks.py) | Draw lightning, glass, wings, crystals and cuts frame by frame. |
| [sim_flipbooks.py](skills/roblox-vfx/scripts/sim_flipbooks.py) | Pack bakes and simulate torn, dissolving [flipbooks](skills/roblox-vfx/references/textures.md) for fire, spray, cuts and gusts. |
| [recolor.py](skills/roblox-vfx/scripts/recolor.py) | Tint the [painted textures](skills/roblox-vfx/references/textures.md) for any element. |
| [bake_kit.py](skills/roblox-vfx/scripts/bake_kit.py) | Turn a kit into [textures to upload and a data module](skills/roblox-vfx/references/roblox.md). |
| [Trace.luau](skills/roblox-debug/scripts/Trace.luau) | Keep a bounded, ordered record of one operation across stages while debugging. |

The `.mjs` tools use `node` 22 or later with no additional packages. The effect tools in `.py` files use Python 3 with numpy and Pillow. Editor scripts run inside their respective applications. Installing the plugin does not upload assets, purchase items, or publish a game.

[Design and verification](docs/design.md) · [License](LICENSE)
