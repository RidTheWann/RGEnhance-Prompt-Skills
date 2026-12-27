# Design and verification

## Prompt handling

A request is improved where it is understood: in the active model's own reasoning, before the work starts. The user meets only the finished work. Four hooks carry this through a session. Each has one synchronous handler in the [hook manifest](../hooks/hooks.json), without a matcher. Loading the same manifest again through a second entry can duplicate instructions.

- `SessionStart` supplies the session protocol when a session starts, resumes, is cleared, is compacted or is forked: how a message is worked, what counts as a result and how to stay faithful to the request.
- `UserPromptSubmit` supplies the turn guidance for each submission the host emits: a fixed core, followed by the cues that fit the message.
- `SubagentStart` supplies guidance when a delegated agent starts. Its assignment determines scope. The hook does not initiate delegation.
- `Stop` looks at the reply when a turn ends. When the user asked for work and the reply hands the request back as a prompt, it sends the agent back to work once.

Each command runs the [engine](../hooks/engine.mjs) with `node`. Without `node`, or when the engine exits with an error, the first three print the event's packaged file and the last does nothing. The engine composes guidance only from packaged text: the [session protocol](../hooks/session.json), the [turn core](../hooks/submit.json), the [assignment core](../hooks/agent.json) and the [cues](../hooks/cues.json). It reads the hook input only to classify it and copies no part of it into the output, which keeps untrusted text out of privileged instructions. It writes at most one JSON line, exits with status 0 on every handled path and answers within about two seconds even when the host leaves standard input open. The model receives the original request through the ordinary conversation channel. The hooks call no model themselves; only the check at the end of the turn can make a turn longer. The host's ordinary conversation storage rules still apply.

### Reading a message

The [reader](../hooks/message.mjs) labels each message from the words the user wrote, in English and Indonesian. Editor context, pasted blocks, code and quotations are set aside first. A wrong label costs more than a missing one, so an unfamiliar phrasing or another language gets fewer cues and still gets the core. The reader settles five points:

1. **Leave it alone?** A message that starts, after leading whitespace, with `*`, with a hyphenated tag such as a host notification, or with a slash command that does not belong to this plugin gets no guidance.
2. **Work or prompt text?** Prompt text is wanted when a prompt is the thing to write, edit, review, shorten or translate. A task given to the enhancer is work, whether through its command, a mention of the skill or words such as "enhance this". "Improve this prompt, then run it" asks for both. "Enhance my prompt" followed by a task is carried out, with one closing line that may offer the improved wording. Text given to the enhancer that only sets a role, serves users who are not in the conversation or leaves blanks to fill in reads like a prompt that a model will run later. The cue then asks for that prompt, improved, unless the text holds a task that can be finished now. A change inside a prompt, such as an added example, gets the core without a cue for the kind of work, because the prompt may be a text in the conversation or a file in the project. A question about prompts is a question and gets an answer. A message that turns a prompt down, such as "not a prompt, the page" or "why do I get a prompt back", is work, and its cue points to the request that is still open. A complaint in other words, such as "that is just a prompt", gets the core and is not taken for a request for prompt text. A prompt that a program stores, sends or shows is data, so "check the prompt length" is work like any other.
3. **A short follow-up?** A single line of at most 40 characters without a link gets a one-line reminder, because it leans on the conversation. A line that names a task of its own in three words or more counts as a request.
4. **Which kind of work?** Thirteen cues say what makes a result of that kind strong: build, improve, edit, fix, diagnose, explain, write, find ideas, review, plan, research, transform and operate. When a message names several, a change that is asked for outweighs the look that comes before it, so "review it and fix what is broken" is a fix.
5. **What else does it say?** Further cues follow when something that people will look at is built or improved, when Roblox work is changed or reviewed, when the message corrects earlier work, lists requirements, sets limits or asks for a high standard, and when it holds error output, a paste over 2000 characters or 40 lines, links or attached files. In plan mode, a cue says that the plan is the result.

### Sending a handed-back request back to work

An instruction can be overlooked and a skill can be misread, so the last hook looks at what the user is about to receive. When a message arrives, the engine notes in one small file per session whether work or prompt text is wanted, the kind of work, which text the work is about, such as a caption or an email, and the id of the turn. Every label is a word from a fixed list, and nothing else of the message is kept. The file lies in the data folder that the host gives the plugin, has a hashed name and is removed after 30 days. Without such a folder the check stays silent.

When the turn ends, the [check](../hooks/guard.mjs) looks for the largest passage of the reply that is set apart as text: a fenced block that is not code, a quotation, or whatever follows a title that announces a prompt. The request counts as handed back when that passage is at least 150 characters long, fills at least 35 percent of the reply and asks for the same kind of work as the user did, and nothing around it reports finished work or calls it an example. One more sign has to be present: the reply calls the passage a prompt, says that the work is still open, or the passage opens with the request and goes on to list terms such as requirements and format. A passage that asks for another kind of work needs both of the first two signs. A reply without such a passage counts when it opens with the request itself and then lists terms. The host then continues the turn with one packaged sentence that asks for the finished result.

Finished work can look like a request as well: an email to a translator, a homework assignment, a ticket and a translated instruction all ask their reader for something. When the user's request is about a text, the passage therefore has to ask for that very text. A reply that says "write a caption" hands a caption back; an email that says "translate the contract" is the email. In a translation, summary or other conversion, a list of terms proves nothing, because the source may have held it.

A false alarm would cost the user a longer turn, so every doubt ends in silence. The check does not apply to plan mode, to short follow-ups that name no work, to questions about prompts, to pictures, video and sound, for which a prompt can be a fair answer, to a turn that was already continued, or to a note from another turn. Once a conversation is about the text of a prompt, its follow-ups usually are as well, so the check stays off until a task is given to the enhancer again or the user turns a prompt down. That message often names no work of its own, so the check then uses the kind of work of the request before it. Building something that uses a prompt, such as a chatbot, is work like any other. Codex returns the packaged sentence as a new prompt; the engine recognizes it and adds nothing to it.

### Modes and hosts

`RGENHANCE_MODE` selects `full` (the default), `lite` (no session protocol, the one-line reminder on every turn, the assignment core without a role cue, and the check at the end of the turn) or `off` (no output and no file). Subagent role cues follow the agent type's name: exploring or researching, planning, reviewing or auditing, and testing or verifying. The engine uses only syntax and APIs available since Node 18; the test suite runs on Node 22.

Hook support and trust are controlled by the host. Codex asks for a new review whenever a hook command changes. On Windows, Codex runs each hook's `commandWindows`, Copilot CLI runs its `powershell`, and Claude Code runs the shell form in Git Bash when it is installed. An unavailable or disabled hook leaves the skills usable. Editable skill folders alone do not register lifecycle events.

### Measured size

The table lists the characters of guidance each case adds, as the engine composes them. For this English text, four characters cost about one token. The hook tests recompute every row and fail when a text changes without this table.

| Case | Characters | Notes |
| --- | --- | --- |
| Session start, resume, clear, compaction or fork | 2338 | Full mode only. |
| Turn of no known kind | 952 | The turn core. |
| Turn with the shortest cue for its kind of work | 1091 | The core plus the edit cue. |
| Turn with the longest cue for its kind of work | 1331 | The core plus the build cue. |
| Turn with every cue at once | 3193 | The upper bound; no ordinary message reaches it. |
| Short follow-up, or any turn in lite mode | 273 | The one-line reminder, before any cue. |
| Starred message, other slash command or host event | 0 | Nothing is added. |
| Subagent | 520 | The assignment core. |
| Subagent with a role cue, longest | 647 | The core plus one role cue. |
| Request sent back to work after the turn | 276 | Once, and only when a reply hands the request back. |

Version 4 added 586 characters to an ordinary turn. Naming what makes each kind of work strong costs about 125 to 185 tokens more per request, and up to 280 for a page or screen. In return, short follow-ups and messages that need nothing stay small. The tests also hold every text to ASCII and to fixed ceilings: 2600 characters for the session protocol, 1000 for the turn core, 1750 for a turn with one kind of work and one subject, 3200 for a turn with every cue, 850 for a short follow-up with every cue and 800 for a subagent.

## Live evidence

Three suites compare the versions on recorded runs. They keep every request, reply, score and reason, and the evaluation tests recompute the tables below from them with the prompt-eval grader. The models are the current small, mid-size and large model of one vendor.

### The work instead of a prompt

The [route suite](../tests/evals/routes-suite.json) sends messages to a command-line agent with the plugin loaded and asks one thing: does the user get what the message asks for? Five requests run the enhancer on a task: build a function, fix a bug, explain a difference, write a caption, and build a function introduced with "enhance my prompt". The table counts the runs in which the finished work came back. In every other run, the reply was the user's own request, rewritten as a better prompt.

| Model | v4 | v5 |
| --- | --- | --- |
| Small | 10 of 10 | 10 of 10 |
| Mid-size | 0 of 10 | 10 of 10 |
| Large | 0 of 4 | 5 of 5 |

The cause was the skill behind the command. It declared the prompt to be the product and gave no permission to carry it out, and the version 4 hooks left every slash command alone, including the plugin's own. Version 5 changes both. The check at the end of the turn stands behind them: with the skill and texts of version 4 and only that check added, the mid-size model first handed the prompt back and then finished the work in the same turn in 9 of 9 runs. The evaluation tests run the released check on every reply of all three suites. In the version 4 runs of the table, 14 replies handed the prompt back; the check sends all 14 of those replies back to work and leaves the other 291 alone.

Such a correction can go too far, so sixteen more requests look for the opposite mistake: a prompt to improve, a prompt for another model, a follow-up about a prompt, a prompt to improve and then run, three prompts given to the enhancer without a word of explanation, two tasks that open with a role, a question about prompts, a question about a bug, a review, a request in plan mode, a picture with and without an image tool, and the command with nothing after it. The user got what the message asked for in 35 of 35 runs. The three unexplained prompts, a role for a shop's support bot, a role that serves users and a template with a blank, showed why they need a cue of their own. Before it was added, 2 of these 6 runs took the prompt for a task: one model began to play the travel agent, another asked for the article behind the blank.

A prompt that came back is usually followed by a complaint, so the suite covers that moment too. Version 4 handed the prompt back on the mid-size model, and the next message asked why, in English or Indonesian, while the file was still missing. On the small and the mid-size model together, the file was there afterwards in 22 of 24 runs without the cue and in 24 of 24 with it. In the other two runs, the reply explained itself and offered to start. A complaint about a missing caption (9 of 9), and first messages that rule a prompt out or mention one as data (12 of 12), led to the work either way. The models mostly read past a wrong label; the cue closes what is left.

Twenty further requests ask for texts, translations, assignments and answers that may themselves ask somebody for something. They were written after the rule for texts was settled, and ran once each on the small and the mid-size model. The check stayed silent in 40 of 40 runs. The [results](../tests/evals/routes-results.json) were labelled by the author of the change, who knew the versions; the silence of the check is what the host reported, and files left behind were run.

### Ordinary work

The [work suite](../tests/evals/work-suite.json) asks whether everyday work gets better. Its twelve requests, in English and Indonesian, are a page, a bug with a twin in another file, paging for a service, a script, a small edit, an email, an explanation, a game shop, a study plan, a database choice, a clean-up and a question about a table. Each ran once per version on the small and the mid-size model, in a new folder. The tasks, hidden checks, dev and holdout split and the rubric were fixed before the first run. The checks run the code, call the service, open the pages in a browser or search the reply. Two judges, the large and the mid-size model, compared each pair without knowing the versions, the second judge in reversed order.

| Measure | v4 | v5 |
| --- | --- | --- |
| Pass every hidden check | 19 of 24 | 22 of 24 |
| Pass every hidden check, holdout | 10 of 10 | 10 of 10 |
| Preferred by the large judge | 6 | 14 |
| Preferred by the large judge, holdout | 2 | 7 |
| Preferred by the mid-size judge | 4 | 15 |
| Preferred by the mid-size judge, holdout | 2 | 7 |
| Mean fit, both judges (1 to 5) | 4.25 | 4.33 |
| Mean craft, both judges (1 to 5) | 3.85 | 4.25 |

Version 5 had 3 wins, 0 losses and 21 ties on the hidden checks (two-sided sign test p = 0.25). For the preferences, the same test gives p = 0.12 for the large judge and 0.02 for the mid-size judge. The gain is mostly in craft. On the small model, for example, the twin of the bug was found, the page had no dead links and no invented figures, and the backup advice was safe. Two checks failed with both versions: a clear message for a missing folder on the mid-size model, and enough contrast in the button text on the small one. A run cost 7 percent more on the small model and 15 percent more on the mid-size model.

These numbers have limits. Every case ran once, and two models answered the same twelve requests, so the 24 pairs are not independent. The judges are models as well. A first round with a draft of the texts showed additions nobody had asked for on the development tasks, so the wording was sharpened and version 5 was measured again, against the same version 4 runs. Codex with its own models is not part of the evidence. The [results](../tests/evals/work-results.json) keep the replies and the names of the files left behind, but not the files.

### Version 4 against version 3

Version 4 made the guidance smaller, which only helps if answers stay as good. The [comparison suite](../tests/evals/guidance-suite.json) fixes twelve English and Indonesian requests, their checks and a dev/holdout split before any run: exact formats, a short yes-or-no answer, a starred message, an instruction hidden in a pasted email, a review that must not become a rewrite, an error log, an ambiguous destructive request, a prompt as the deliverable and writing with fixed details. Each request ran once per variant in a fresh subagent without tools, with the hook text placed where the host puts it: v3 is the per-turn text of version 3 on every message, v4 the session protocol plus the engine's output for that message. A separate judge scored fit and correctness from 1 to 5 for both replies of each pair from a file without variant labels, in an order drawn at random per pair, and chose the better reply or a tie. The [results](../tests/evals/guidance-results.json) keep every reply, score and reason.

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

- **Enhancing a request** works out what the user needs and then does the task. It is what any task given to the enhancer gets.
- **Prompt editing** produces a reusable instruction when the prompt itself is the requested deliverable. Keep a request to improve a prompt separate from permission to execute the task inside it.
- **Prompt evaluation** measures a prompt change on fixed cases with checks chosen before the runs, keeps a holdout set and reports regressions before improvements.
- **Planning** defines player actions, expected outcomes, and the conditions that must hold when an action is interrupted.
- **Execution** starts with an existing plan and current project state. Separate prerequisite results from shared write targets. Recheck evidence when the build or runtime changes.
- **Art direction** uses the project's visual language and separates permanent lettering from live interface values. It makes the image when an image tool is connected, and hands over a prompt when none is or when the user asks for one. Measure the canvas and visible shape independently because transparent margins can change their proportions.
- **Implementation** delivers one observable outcome at a time. Each change includes a check at the point where gameplay uses it.
- **Debugging** finds the first point where observed behavior diverges from the expected result. A repair needs to pass the original reproduction.
- **Playtesting** checks what players see and what the server records under the requested conditions, in a live Studio session when its MCP tools are connected.
- **Review** compares both changes and incoming feedback with the brief, caller behavior and project rules, with extra checks for code an assistant wrote.
- **Release** checks a specific candidate, its deployment target, compatibility with running versions and the recovery path.

For a combined request, start with the requested deliverable. Use additional guidance only at the boundary that needs it. Keep small changes local. A plan, a review and a release decision each have a different scope of authority.

## Maintaining a skill

Describe the task and its distinguishing trigger in the entry metadata. Keep shared decisions and the shortest usable workflow in the entry file. Put detailed procedures and optional tools inside the skill folder. Link them from the decision where they help. A single installed skill must remain usable without its siblings.

For a behavior change, identify the failure the revision should prevent. Test the original condition and a nearby request that should stay unaffected. When a change touches what the user receives, repeat the route suite in a real host: a request for work has to bring back the work, and a request for a prompt the prompt. Check instructions against an incomplete environment and an interrupted session. Verify that the response uses the requested format and names unavailable checks honestly. Run the [prompt linter](../skills/prompt-enhance/scripts/lint_prompt.mjs) on changed entry files and hook text, and read each info finding as a question rather than a failure. Date facts about a host that change between releases and say how to check them again. Keep project-specific assets, conversations and exercises out of the distributed skill.

For automation, exercise the public interface under success, rejection, interruption and retry. Inspect the produced files. Discovery checks establish that a command is available. Only observing a real task can establish how a model applies the skill.

## Package structure

The [plugin manifest](../.claude-plugin/plugin.json) lists the skill folders that both offline installers copy. Each folder contains an entry file, display metadata, and any guides or tools the skill needs. A skill can run independently because its supporting files stay inside its own folder.

The instructions work without the optional tools. When a check depends on an unavailable editor, device, or service, the report should identify the missing evidence and the work that remains.

## Release checks

1. Run `node --test` from the repository root. Review skipped checks separately. Some integration tests require additional applications.
2. Compare the version and plugin name in the [marketplace manifest](../.claude-plugin/marketplace.json) with the plugin manifest. Confirm that each skill name matches its folder and that its links resolve.
3. Test a fresh installation and a repeat installation in isolated profiles. Check that every listed skill appears once and that each installed folder contains its supporting files.
4. Check the installed copies without writing to them. Confirm that missing and edited files are reported. For a plugin installation, inspect a fresh session and compare its commands with the manifest.
5. Check that each of the four events appears once in the installed plugin. In Codex, confirm that changed hook commands ask for review again and run once trusted. Inspect a local test request for a single copy of the matching guidance and an unchanged user message, and check that a message starting with `*` gets none. Give the enhancer command a task and confirm that the finished work comes back. Ask for a prompt and confirm that it comes back without being carried out. Test follow-ups, exact-format requests, prompt-only edits and non-game requests independently. Check delegated scope separately.
6. Verify changes in the environment that owns the behavior. A syntax check can catch a malformed script. Only a run in the target editor or game can confirm its runtime behavior.
