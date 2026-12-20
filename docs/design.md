# Design and verification

## Choosing a workflow

Choose a skill according to the decision you need to make.

- **Planning** defines player actions, expected outcomes, and the conditions that must hold when an action is interrupted.
- **Art direction** uses the project's visual language and separates permanent lettering from live interface values. Measure the canvas and visible shape independently because transparent margins can change their proportions.
- **Implementation** delivers one observable outcome at a time. Each change includes a check at the point where gameplay uses it.
- **Debugging** finds the first point where observed behavior diverges from the expected result. A repair needs to pass the original reproduction.
- **Playtesting** checks what players see and what the server records under the requested conditions.
- **Review** assesses whether the change meets the brief and which risks remain before release.

## Package structure

The [plugin manifest](../.claude-plugin/plugin.json) lists the skill folders that both offline installers copy. Each folder contains an entry file, display metadata, and any guides or tools the skill needs. A skill can run independently because its supporting files stay inside its own folder.

The instructions work without the optional tools. When a check depends on an unavailable editor, device, or service, the report should identify the missing evidence and the work that remains.

## Release checks

1. Run `node --test` from the repository root. Review skipped checks separately. Some integration tests require additional applications.
2. Compare the version and plugin name in the [marketplace manifest](../.claude-plugin/marketplace.json) with the plugin manifest. Confirm that each skill name matches its folder and that its links resolve.
3. Test a fresh installation and a repeat installation in isolated profiles. Check that every listed skill appears once and that each installed folder contains its supporting files.
4. Verify changes in the environment that owns the behavior. A syntax check can catch a malformed script. Only a run in the target editor or game can confirm its runtime behavior.
