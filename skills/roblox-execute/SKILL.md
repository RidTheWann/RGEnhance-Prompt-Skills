---
name: roblox-execute
description: "Use when implementing a Roblox work list, resuming a partially built feature, coordinating dependent changes or checking which tasks are ready. For an idea or a plan without implementation use roblox-plan. For a direct build without a work list use roblox-game-dev."
---

# Run or resume a plan

Work in the user's language. Identify the requested scope and the latest decisions. For a readiness check, inspect and report only. For implementation, continue through the requested scope without stopping after each completed task. Use the current project format. A conversation is enough.

## Recover the actual starting state

- Read the plan, relevant project rules, active changes, generated outputs and available checks. Locate the authoritative copy of each asset or script. Check for unsaved editor changes before allowing a sync to overwrite them.
- On resumption, compare the current build, place, source files, import settings and unfinished work with the last checkpoint. Inspect the actual result of interrupted operations before retrying. Reconcile partial writes and recheck claims affected by drift. Never replace a user's work to recover a clean baseline.
- Compare requested outcomes with covered checks. Give each prerequisite an observable result. Eliminate dependency loops by proving a shared contract first or joining work that must land together. Separate missing access, unresolved decisions and actual failures.

## Choose the next task

Pick the ready outcome that resolves the most consequential uncertainty or enables the most other work. Follow it from input to authoritative state and player feedback. Mark the exact files, synchronized instances, source rigs and exported resources it can change. Treat multiple names for one resource as a single write target.

Serialize edits sharing a target, a live editor session or a mutable test store. Separate workspaces isolate files only. Check sync roots and service configuration before running concurrent tests. Use existing project isolation if needed. Never create a new branch, worker or public ticket solely because a task list exists.

For a structured plan, the optional [plan checker](scripts/check_plan.mjs) can find missing coverage, stale checks, conflicts and available tasks, propose the next task and group the remaining work into batches that can run together. See the [input and report fields](references/plan-format.md). Do not require conversion or a tool installation for an ordinary plan.

## Implement one observable change

1. State what must change and what must remain true. Locate the project check that can distinguish those outcomes. Run a baseline. If the behavior already works, verify the requirement before deciding whether any edit remains necessary.
2. For new logic or a repair, capture the missing behavior at its public boundary. Confirm the failure has the expected cause. Change the smallest owning rule and its required integration points. For asset work, compare the imported output with the source at gameplay scale.
3. Verify the intended change, a harmful alternative and recovery. Record the build, environment, check, expected and observed result. If the test failed, inspect the earliest disagreement before changing the implementation again. If the environment is missing, carry the check forward as blocked.
4. Inspect the diff for omissions, accidental scope changes and changes to adjacent callers. Resume dependent work only when its prerequisites hold. Continue independent tasks while a blocker remains. Use the relevant domain guide in roblox-game-dev when available.

## Integrate and hand off

Rerun the affected checks on the combined result. Revisit earlier assumptions invalidated by later edits. Compare the full change with the original request, including explicit exclusions. Account for uncommitted files and editor changes.

Report the delivered outcomes, evidence, unresolved work and next safe action. For a pause, preserve the build identity, changed resources, failed or missing checks and the condition that lets work resume. Point to the current source of truth. Keep handoffs in the conversation unless the project or user needs a durable record. Do not publish or discard work as part of a handoff.
