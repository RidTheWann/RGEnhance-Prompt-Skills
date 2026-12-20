# Design and verification

## Prompt handling

The plugin uses the default [hook manifest](../hooks/hooks.json). Each event has one synchronous handler without a matcher. Loading the same manifest again through a second entry can duplicate instructions.

- `UserPromptSubmit` supplies guidance for each submission the host emits. The agent interprets the request using the conversation, including corrections, exact output requirements and any limits on action.
- `SubagentStart` supplies guidance when a delegated agent starts. Its assignment determines scope. The hook does not initiate delegation.

The handlers emit a fixed `hookSpecificOutput.additionalContext` for the corresponding event. This keeps untrusted text out of privileged instructions. The commands read only a packaged JSON file and ignore standard input. The model receives the original request through the ordinary conversation channel and adapts its working prompt to that request. The hooks do not request a second generation or submit a new turn. The host's ordinary conversation storage rules still apply.

Hook support and trust are controlled by the host. An unavailable or disabled hook leaves the manual prompt editor usable. Editable skill folders alone do not register lifecycle events.

## Choosing a workflow

Choose a skill according to the decision you need to make.

- **Prompt editing** produces a reusable instruction when the prompt itself is the requested deliverable. Keep a request to improve a prompt separate from permission to execute the task inside it.
- **Planning** defines player actions, expected outcomes, and the conditions that must hold when an action is interrupted.
- **Execution** starts with an existing plan and current project state. Separate prerequisite results from shared write targets. Recheck evidence when the build or runtime changes.
- **Art direction** uses the project's visual language and separates permanent lettering from live interface values. Measure the canvas and visible shape independently because transparent margins can change their proportions.
- **Implementation** delivers one observable outcome at a time. Each change includes a check at the point where gameplay uses it.
- **Debugging** finds the first point where observed behavior diverges from the expected result. A repair needs to pass the original reproduction.
- **Playtesting** checks what players see and what the server records under the requested conditions.
- **Review** compares both changes and incoming feedback with the brief, caller behavior and project rules.
- **Release** checks a specific candidate, its deployment target, compatibility with running versions and the recovery path.

For a combined request, start with the requested deliverable. Use additional guidance only at the boundary that needs it. Keep small changes local. A plan, a review and a release decision each have a different scope of authority.

## Maintaining a skill

Describe the task and its distinguishing trigger in the entry metadata. Keep shared decisions and the shortest usable workflow in the entry file. Put detailed procedures and optional tools inside the skill folder. Link them from the decision where they help. A single installed skill must remain usable without its siblings.

For a behavior change, identify the failure the revision should prevent. Test the original condition and a nearby request that should stay unaffected. Check instructions against an incomplete environment and an interrupted session. Verify that the response uses the requested format and names unavailable checks honestly. Keep project-specific assets, conversations and exercises out of the distributed skill.

For automation, exercise the public interface under success, rejection, interruption and retry. Inspect the produced files. Discovery checks establish that a command is available. Only observing a real task can establish how a model applies the skill.

## Package structure

The [plugin manifest](../.claude-plugin/plugin.json) lists the skill folders that both offline installers copy. Each folder contains an entry file, display metadata, and any guides or tools the skill needs. A skill can run independently because its supporting files stay inside its own folder.

The instructions work without the optional tools. When a check depends on an unavailable editor, device, or service, the report should identify the missing evidence and the work that remains.

## Release checks

1. Run `node --test` from the repository root. Review skipped checks separately. Some integration tests require additional applications.
2. Compare the version and plugin name in the [marketplace manifest](../.claude-plugin/marketplace.json) with the plugin manifest. Confirm that each skill name matches its folder and that its links resolve.
3. Test a fresh installation and a repeat installation in isolated profiles. Check that every listed skill appears once and that each installed folder contains its supporting files.
4. Check the installed copies without writing to them. Confirm that missing and edited files are reported. For a plugin installation, inspect a fresh session and compare its commands with the manifest.
5. Check that each event appears once in the installed plugin. Inspect a local test request for a single copy of the matching guidance and an unchanged user message. Test follow-ups, exact-format requests, prompt-only edits and non-game requests independently. Check delegated scope separately.
6. Verify changes in the environment that owns the behavior. A syntax check can catch a malformed script. Only a run in the target editor or game can confirm its runtime behavior.
