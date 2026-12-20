# Write for the recipient

Find the section that matches who reads the prompt. Combine sections when a prompt has two readers, such as a system prompt that also describes tools.

## Chat assistant, one request

- Open with the outcome and the reader of the answer, then the material, then the constraints.
- Give the length, format and tone in one place.
- Say what to do when information is missing: ask, state an assumption, or mark the gap.

## System prompt or standing instructions

- Describe the situation the assistant works in, who it serves and what good help looks like there, before any rules.
- Give each rule its reason, so the assistant can handle cases the rules did not foresee.
- Separate fixed policy from defaults the user may change in conversation.
- Say how to handle requests outside the scope: answer briefly, redirect, or decline with a reason.
- Keep it stable and free of per-request details, so it can be cached and reused.

## Coding agent task

- Name the behavior to change, where it lives (files, functions, commands) and the behavior that must stay the same.
- State the verification: the test or command that proves the change, and what result counts as passing.
- Bound the edit: which files or areas may change, and whether new dependencies, migrations or public interface changes need approval.
- Ask for a short report of what changed and which checks ran, with failures reported as failures.
- Point to existing conventions to follow rather than restating them.

## Subagent brief

The subagent starts without the conversation, so the brief is all it knows.

- State the goal it serves and the specific piece assigned, with the boundary of that piece.
- Include what is already known: exact paths, findings so far, approaches ruled out and why.
- Specify the result shape the caller needs, such as a list of locations with one reason each, and its length.
- Ask it to separate what it verified from what it assumed, and to list open questions last.
- Say whether it may change anything or only report.

## Structured output and extraction

- Define a schema with types, required fields and allowed values; use the platform's structured output feature when it has one.
- Say how to represent unknown or absent values (for example `null`), so the model does not invent them.
- Give one complete example that satisfies the schema, plus an edge case if inputs vary.
- Keep explanation out of the structure, or give it a dedicated field.

## Research and analysis

- State the question, the decision it informs and the period that matters, with the current date.
- Say which sources count, how to treat conflicting sources and what to do when nothing reliable turns up.
- Ask for claims with their sources and dates, facts separated from inferences, and a confidence level where it matters.
- Set the depth: a quick answer with the best source, or a survey with a comparison table.

## Image generation and editing

- Describe one main subject and what it is doing, then composition and framing, setting, style or medium, lighting and color.
- Give the aspect ratio and the intended use (thumbnail, icon, print), which drives composition and legibility.
- Put any text to render in quotes, exactly as it should appear, or say there is no text.
- Describe the wanted result in positive terms; use a dedicated negative field only when the model offers one.
- For edits, say what changes and what stays identical. For references, say what each one is for: style, layout, character or palette.

## Video generation

- Treat each shot as one subject, one action and one camera behavior (static, pan, push in, orbit), with its duration.
- Keep names, clothing, props and lighting identical across shots that should match.
- Describe motion speed and timing; describe dialogue and sound separately from the visuals.
- Use start or end frames when the model accepts them and continuity matters.

## Voice, speech and music

- Voice: age range, tone, pace, accent and emotion, set per line when it changes; spell unusual names the way they should sound; use punctuation for pauses.
- Music: genre, tempo, mood, instruments, structure (intro, verse, chorus), length, and whether there are vocals; supply lyrics separately.

## Grader or judge prompt

- Define the criteria before seeing results, with an anchor for each score or a clear pass condition.
- Ask the judge to quote the evidence from the response for each criterion before giving the verdict.
- For comparisons, hide which version is which and randomize the order.
- Require a fixed output schema, so verdicts can be counted.
- Check the judge on a few hand-labeled examples before trusting it at scale.

## Skill, tool and command descriptions

- Lead with when to use it: the situations, requests and keywords that should trigger it, then what it does.
- Say what it is not for when a neighboring skill or tool overlaps.
- Stay within the platform's length limit; skill descriptions in this plugin stay under 1024 characters.
- For tool parameters, give units, formats, allowed values and a short example.
