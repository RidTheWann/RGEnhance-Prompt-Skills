# Design and verification

## Prompt handling

The plugin registers one synchronous handler per event in its [hook manifest](../hooks/hooks.json), without a matcher. Loading the same manifest again through a second entry can duplicate instructions.

- `SessionStart` supplies the session protocol when a session starts, resumes, is cleared, is compacted or is forked. It carries the rules every turn would otherwise repeat.
- `UserPromptSubmit` supplies guidance for each submission the host emits. The agent interprets the request using the conversation, including corrections, exact output requirements and any limits on action.
- `SubagentStart` supplies guidance when a delegated agent starts. Its assignment determines scope. The hook does not initiate delegation.

Each command runs the [engine](../hooks/engine.mjs) with `node`. Without `node` it prints the event's packaged file, and the shell form also prints that file when the engine exits with an error. The engine composes guidance only from packaged text: the [session protocol](../hooks/session.json), the [turn core](../hooks/submit.json), the [assignment core](../hooks/agent.json) and the [cues](../hooks/cues.json). It reads the hook input only to classify the message and copies no part of it into the output, which keeps untrusted text out of privileged instructions. It writes at most one JSON line, exits with status 0 on every handled path and answers within about two seconds even when the host leaves standard input open. The model receives the original request through the ordinary conversation channel and adapts its working prompt to that request. The hooks do not request a second generation or submit a new turn. The host's ordinary conversation storage rules still apply.

The engine classifies a message in this order:

1. A message that starts, after leading whitespace, with a hyphenated tag such as a host notification, with `*` or with a slash command gets no guidance.
2. A single line of at most 40 characters without a link gets the one-line reminder, plus the files cue when files are attached.
3. Any other message gets the turn core, followed by a cue for each of these it contains: error output, a paste over 2000 characters or 40 lines, links and attached files.

`RGENHANCE_MODE` selects `full` (the default), `lite` (no session protocol, the one-line reminder on every turn and the assignment core without a role cue) or `off` (no output). Subagent role cues follow the agent type's name: exploring or researching, planning, reviewing or auditing, and testing or verifying. The engine uses only syntax and APIs available since Node 18; the test suite runs on Node 22.

Hook support and trust are controlled by the host. Codex asks for a new review whenever a hook command changes. On Windows, Codex runs each hook's PowerShell form, and Claude Code runs the shell form in Git Bash when it is installed. An unavailable or disabled hook leaves the manual prompt editor usable. Editable skill folders alone do not register lifecycle events.

### Measured size

The table lists the characters of guidance each case adds, as the engine composes them. For this English text, four characters cost about one token. The hook tests recompute every row and fail when a text changes without this table.

| Case | Characters | Notes |
| --- | --- | --- |
| Session start, resume, clear, compaction or fork | 2256 | Full mode only. |
| Ordinary turn | 586 | The turn core. |
| Turn with all four cues | 1002 | The core plus the logs, paste, links and files cues. |
| Short follow-up, or any turn in lite mode | 165 | The one-line reminder. |
| Starred message, slash command or host event | 0 | Nothing is added. |
| Subagent | 452 | The assignment core. |
| Subagent with a role cue, longest | 576 | The core plus one role cue. |

The previous version added the same 982 characters to every submission, host events included, and 579 to every subagent. Moving the shared rules into the session protocol makes an ordinary turn about 40 percent smaller, so a session sends less in total after its sixth ordinary turn, and sooner when it has short follow-ups or host events. The tests also hold every text to ASCII and to fixed ceilings: 2600 characters for the session protocol, 1100 for a turn, 300 for the one-line reminder and 800 for a subagent.

### Live comparison

Smaller guidance only helps if answers stay as good. The [comparison suite](../tests/evals/guidance-suite.json) fixes twelve English and Indonesian requests, their checks and a dev/holdout split before any run: exact formats, a short yes-or-no answer, a starred message, an instruction hidden in a pasted email, a review that must not become a rewrite, an error log, an ambiguous destructive request, a prompt as the deliverable and writing with fixed details. Each request ran once per variant in a fresh subagent without tools, with the hook text placed where the host puts it: v3 is the previous per-turn text on every message, v4 the session protocol plus the engine's output for that message. A separate judge scored fit and correctness from 1 to 5 for both replies of each pair from a file without variant labels, in an order drawn at random per pair, and chose the better reply or a tie. The [results](../tests/evals/guidance-results.json) keep every reply, score and reason, and the evaluation tests recompute the table below from them with the prompt-eval grader.

| Measure | v3 | v4 |
| --- | --- | --- |
| Cases passed | 9 of 12 | 10 of 12 |
| Holdout cases passed | 2 of 4 | 2 of 4 |
| Mean fit (1 to 5) | 4.58 | 4.75 |
| Mean correctness (1 to 5) | 4.58 | 4.75 |
| Preferred by the judge | 3 | 5 |

v4 had 1 win, 0 losses and 11 ties on the pass criteria (two-sided sign test p = 1.00), and 4 judge ties. Both variants missed the same word limits on two holdout cases. The judge preferred v4 on the short answer, the RemoteEvent explanation, the error log, the destructive request and the short Indonesian question, and v3 on the pasted email (where v4 added advice nobody asked for), the code review and the prompt. With one run per case this shows no regression at a lower per-turn cost; it does not show a significant improvement. Repeat runs, more cases and a second judge model would be needed to claim one.

## Choosing a workflow

Choose a skill according to the decision you need to make.

- **Prompt editing** produces a reusable instruction when the prompt itself is the requested deliverable. Keep a request to improve a prompt separate from permission to execute the task inside it.
- **Prompt evaluation** measures a prompt change on fixed cases with checks chosen before the runs, keeps a holdout set and reports regressions before improvements.
- **Planning** defines player actions, expected outcomes, and the conditions that must hold when an action is interrupted.
- **Execution** starts with an existing plan and current project state. Separate prerequisite results from shared write targets. Recheck evidence when the build or runtime changes.
- **Art direction** uses the project's visual language and separates permanent lettering from live interface values. Measure the canvas and visible shape independently because transparent margins can change their proportions.
- **Implementation** delivers one observable outcome at a time. Each change includes a check at the point where gameplay uses it.
- **Debugging** finds the first point where observed behavior diverges from the expected result. A repair needs to pass the original reproduction.
- **Playtesting** checks what players see and what the server records under the requested conditions, in a live Studio session when its MCP tools are connected.
- **Review** compares both changes and incoming feedback with the brief, caller behavior and project rules, with extra checks for code an assistant wrote.
- **Release** checks a specific candidate, its deployment target, compatibility with running versions and the recovery path.

For a combined request, start with the requested deliverable. Use additional guidance only at the boundary that needs it. Keep small changes local. A plan, a review and a release decision each have a different scope of authority.

## Maintaining a skill

Describe the task and its distinguishing trigger in the entry metadata. Keep shared decisions and the shortest usable workflow in the entry file. Put detailed procedures and optional tools inside the skill folder. Link them from the decision where they help. A single installed skill must remain usable without its siblings.

For a behavior change, identify the failure the revision should prevent. Test the original condition and a nearby request that should stay unaffected. Check instructions against an incomplete environment and an interrupted session. Verify that the response uses the requested format and names unavailable checks honestly. Run the [prompt linter](../skills/prompt-enhance/scripts/lint_prompt.mjs) on changed entry files and hook text, and read each info finding as a question rather than a failure. Date facts about a host that change between releases and say how to check them again. Keep project-specific assets, conversations and exercises out of the distributed skill.

For automation, exercise the public interface under success, rejection, interruption and retry. Inspect the produced files. Discovery checks establish that a command is available. Only observing a real task can establish how a model applies the skill.

## Package structure

The [plugin manifest](../.claude-plugin/plugin.json) lists the skill folders that both offline installers copy. Each folder contains an entry file, display metadata, and any guides or tools the skill needs. A skill can run independently because its supporting files stay inside its own folder.

The instructions work without the optional tools. When a check depends on an unavailable editor, device, or service, the report should identify the missing evidence and the work that remains.

## Release checks

1. Run `node --test` from the repository root. Review skipped checks separately. Some integration tests require additional applications.
2. Compare the version and plugin name in the [marketplace manifest](../.claude-plugin/marketplace.json) with the plugin manifest. Confirm that each skill name matches its folder and that its links resolve.
3. Test a fresh installation and a repeat installation in isolated profiles. Check that every listed skill appears once and that each installed folder contains its supporting files.
4. Check the installed copies without writing to them. Confirm that missing and edited files are reported. For a plugin installation, inspect a fresh session and compare its commands with the manifest.
5. Check that each event appears once in the installed plugin. In Codex, confirm that changed hook commands ask for review again and run once trusted. Inspect a local test request for a single copy of the matching guidance and an unchanged user message, and check that a message starting with `*` gets none. Test follow-ups, exact-format requests, prompt-only edits and non-game requests independently. Check delegated scope separately.
6. Verify changes in the environment that owns the behavior. A syntax check can catch a malformed script. Only a run in the target editor or game can confirm its runtime behavior.
