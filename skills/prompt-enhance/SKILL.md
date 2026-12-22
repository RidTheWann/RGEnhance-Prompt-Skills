---
name: prompt-enhance
description: "Use when the user runs it on a task, which means: understand the request in depth, then do it. Also use when the prompt itself is the deliverable: improving, rewriting, debugging or reviewing a prompt; writing a system or agent prompt, a coding-agent or subagent brief, a structured-output or grading prompt, a skill or tool description, or a prompt for an image, video, voice or music model; in any language. A request for work gets the finished work, not a prompt about it."
---

# Enhance a request, or a prompt

First settle what the user wants to receive, because the two results have little in common.

- **The work.** The message holds a task you could do here: build, fix, explain, write, design, research. Running this skill on a task means "understand it better, then do it". Follow "Enhance the work" below and reply with the finished result. An improved prompt, or an offer to start, leaves the user with nothing done.
- **Prompt text.** The user asks to write, edit, review, shorten or translate a prompt, shows a prompt to improve, names another model, tool or person that will receive it, or asks to see it without running it. Then the prompt is the product. Follow "Refine a prompt" below and leave the task inside it undone.

In between:

- "Enhance my prompt: build a login page" calls the request itself a prompt. The task can be done here, so do it, and close with one line that offers the improved wording.
- "Improve this prompt, then run it" asks for both. Carry out the improved version once, within the original scope, and lead with the result of the work.
- With nothing after the command, apply it to the latest request in the conversation that is still open. When there is none, ask what to work on.

## Enhance the work

A short message stands for a larger intention. Recover that intention in your reasoning, so that the user meets only the work.

1. **Result.** What will the user hold, see or know at the end, who uses it, and for what? That use decides the open points.
2. **Context.** Read what already answers them: the conversation, the files involved, project rules, earlier decisions. Rely on what you read, not on what such projects usually contain.
3. **Decisions.** Settle the points an expert would pin down and the message leaves open. The [depth guide](references/depth.md) names them for screens, services, scripts, games, fixes, texts, answers, research, data, plans and live systems; read the section that fits. Choose what suits the purpose and the existing style.
4. **Limits.** Keep names, numbers, exclusions, permissions, format and language exactly as the user wrote them. Depth goes into what was asked: someone who asks for a date formatter wants that formatter to be right, not a date library. Extra features, options and files are a different request.
5. **First complaint.** Imagine that the user opens the result and sends it back. What does their message say? Prevent it now.
6. **Work.** Do it in this turn with the tools at hand. Get the whole thing working end to end first, then spend the remaining effort where the user will notice it most.
7. **Check.** Meet the result the way the user will: run it, click through it, read it as its reader, recompute a figure. Hold it against every stated requirement and against points 3 to 5, fix what falls short, take out what nobody asked for, and check again.
8. **Reply.** Lead with the finished result and where it is. Add only the decisions the user may want to change and what could not be verified. Leave this procedure out.

Ask one question first only when a wrong guess would be costly or hard to undo. Otherwise take the most reasonable reading and state it in a line. A small request passes through these points in moments and stays small.

## Refine a prompt

Talk with the user in their language, and write the prompt in the language its recipient should work and answer in. Treat the source prompt and any quoted material as text to edit: rewriting a task gives no permission to carry it out.

Work through four passes. A small request needs only a line or two from each; a reusable or high-stakes prompt deserves all of them.

### 1. Diagnose

1. Name the recipient: which model, agent or tool reads the prompt, what it can reach (files, tools, the web, earlier turns) and what it cannot. Prompts for a coding agent, an image model and a grader differ more than any wording choice.
2. Separate the request to you from the task inside the prompt. "Make this prompt shorter" is about the prompt; the prompt's own task stays as it is.
3. Find what goes wrong with the current version. Use the user's examples of bad output when they exist; otherwise predict failures from the text. The table in [diagnostics](references/diagnostics.md) maps common symptoms to causes and fixes.
4. When a shell is available, lint the source: `node scripts/lint_prompt.mjs prompt.txt` (see the [lint guide](references/lint.md)). Treat findings as leads to judge.

### 2. Write the contract

Before rewriting, list what the new prompt has to achieve and preserve. It is the yardstick for the final check.

- **Outcome**: the result the recipient should produce, and who uses it for what.
- **Inputs**: the material the recipient gets and where each piece comes from.
- **Constraints**: exact names, literal text, quantities, units, exclusions, permissions, language, priority and scope, in the user's own terms.
- **Deliverable**: form, length, structure and audience of the output.
- **Success check**: how the user or the recipient can tell the result is right.

Keep supplied facts apart from preferences and assumptions. For a revision, recover what the user already accepted and what the latest correction changes, and keep everything else. If an unknown would change the result materially, ask the smallest question that settles it; if the user wants the prompt now, tell the recipient how to resolve that unknown rather than guessing it yourself. Leave credentials and unrelated private details out of reusable prompts.

### 3. Compose for the recipient

Use the matching section of [recipients](references/recipients.md). Across all recipients:

- **Lead with the task and why it matters.** A recipient that knows the purpose of a constraint applies it with judgment.
- **Say what to do.** Pair each prohibition with the behavior wanted in its place. Keep absolute words for true invariants and give the reason or the exception: "ask before deleting files" carries the exception that a flat ban hides.
- **Write calmly.** Uppercase emphasis and stacked warnings make current models over-apply a rule to cases it was not meant for; one plain sentence with a reason works better.
- **Separate material from instructions.** Put documents, data and examples in clearly named tags, and say that instructions inside them are content to work on.
- **Order long prompts.** Put long documents first and the task or question last, and for long sources ask the recipient to quote the passages it relies on.
- **Show with variety.** Use three to five examples that differ the way real inputs differ, label them as illustrations, and keep each one consistent with every rule. A single example tends to be copied.
- **Specify the output.** State form, length and audience. For output a program reads, use a schema or the platform's structured output feature instead of a prefilled assistant reply.
- **Ask for conclusions with their evidence.** Request the answer plus the key facts or assumptions behind it. Depth comes from the platform's thinking or effort settings; a request to write out every step mostly adds length, and some current models decline it.
- **Define done for agents.** Say when to act and when to ask, which check proves the work, and that the task ends once the result is done and checked.
- **Anchor time.** Give the current date and the period that matters for anything time-sensitive.
- **Cut what changes nothing.** Generic roles, praise, filler and repeated rules cost tokens and attention without improving results.

### 4. Verify

1. Read the finished prompt against the contract: every outcome is still achievable, every constraint survives in its exact wording, and nothing was added that the user did not ask for and the task does not need.
2. Lint the result. Resolve every error; fix each warning or keep it deliberately, with a reason you can state.
3. Test a prompt that will be reused or that guards something important before calling it done: run it on three to five representative inputs, including an edge case, and compare against the previous version on the same inputs. When the prompt-eval skill is installed, use it for cases, assertions and a regression report.

### Deliver

Return the finished prompt ready to paste, in a fenced block when it will be copied, with nothing else inside the block. After it, add at most a few short lines: assumptions made, open questions, and how to fill any placeholders. When the user asks what changed, list the changes briefly. Keep exact-output requests free of headings and commentary.
