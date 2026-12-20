---
name: roblox-plan
description: "Turn a Roblox game idea into a feature specification. Clarify mechanics, decide what to prototype, break work into tasks and prioritize delivery. For explicit implementation requests, proceed to the build."
---

# Plan a player experience

Respond in the user's language. Match the requested depth. A settled, narrow change needs only the intended outcome and a way to check it. Keep planning in the conversation unless the user wants a file or existing project practice requires one.

## Establish the rules

1. Find the action a player initiates, what they should perceive, what the server commits, and what must remain true after an interruption. Check existing design notes, relevant code, asset constraints, open work and tests. Distinguish current behavior from proposed behavior.
2. Use the project's names for states and resources. If a word has conflicting meanings, identify the two observable outcomes that differ. Resolve factual questions by inspection. Ask the user only for missing decisions that change scope, player experience, data compatibility or cost. Explain the consequence of each choice and recommend one. Defer questions that depend on an unanswered choice.
3. For an uncertain mechanic, use the [prototype guide](references/prototypes.md) to identify the cheapest observation that could rule it out. For logic, inspect transitions over time. For layout or movement, evaluate at the intended camera and input scale. When a prototype is requested, isolate it from live state and synchronized production folders. Capture the decision it settles and its limitations. Keep experiments out of the shipped feature.

## Resolve the costly uncertainty first

When a project is unfamiliar, trace one existing player action from the initiating input to its persistent result and visible response. Note where control crosses the client, server, editor or storage boundary. Prefer names already used by designers and code. If the same term hides different rules, describe which observable transition distinguishes them.

For competing designs, use the same criteria for each. Compare player impact, authority, migration cost, interruption behavior and what can be proven in the available environment. Pick the lowest-cost test capable of changing the choice. Define when to stop before prototyping. Capture only decisions that would be expensive to rediscover, with the constraint and the condition that would reopen them.

## Specify the change

Describe the starting conditions, player input, authoritative outcome, visible feedback, rejected actions, recovery and exclusions. Include asset, state, networking and persistence contracts only where affected. Separate fixed requirements, reversible assumptions and open decisions. Match every requirement to an observable result and the environment needed to verify it.

For changes spanning sessions, give each independently checkable outcome a stable identifier. Assign only real prerequisites. Confirm that every prerequisite exists and that no dependency chain returns to its start. If the work is blocked in a cycle, isolate the smallest shared contract or combine the inseparable outcomes. Identify what can proceed immediately and what requires a decision.

When saved state or a network contract must change, account for old and new versions running at once. Plan compatible reads, transition of writers, evidence that the old form is unused, then retirement. State how recovery works if an older build cannot read a newer save.

## Make the work executable

Group tasks by independently observable outcomes. Include the owning code or source asset, allowed writes, prerequisite result, acceptance check, target environment and failure signal. Separate implementation order from priority. Resolve dependencies first, then prefer the ready task that reduces the most uncertainty. A shared file can require sequential editing without making one outcome depend on another.

Keep design intent separate from the current list of edits. Where an existing release must stay usable during a change, identify which intermediate states can ship safely. Revisit affected tasks when a requirement changes and preserve unrelated evidence.

## Deliver

Return the requested brief, plan or prioritized work list. A planning request alone does not authorize code changes, publishing tickets or changing game data. For a combined plan-and-build request, implement the first unblocked outcome and continue through the requested scope. Use roblox-execute for an existing task list or roblox-game-dev for a direct build when available. For a test plan alone use roblox-playtest if available.
