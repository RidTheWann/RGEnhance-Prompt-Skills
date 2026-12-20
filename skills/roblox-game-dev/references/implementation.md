# Deliver a feature in verifiable increments

## Establish the contract

Read the project instructions, terminology, decisions and tests that govern the changed behavior. Check for an existing implementation. Reconcile differences between the requested outcome and current code. Resolve accessible facts directly. Reserve questions for decisions that affect correctness, compatibility or the player's experience.

For a large change, list the outcomes that depend on other outcomes. Choose an unblocked player-visible action and follow it through every affected system. For a migration, support both formats until the old callers have been accounted for. Respect the owner's rollout policy.

## Choose an interface

Identify what a caller needs to know about the operation, including units, lifetime, authority, failure and retry. Keep the rule with the state it protects. A module earns its place when it removes repeated decisions from callers. Avoid creating wrappers around single operations without a demonstrated need.

Separate decisions from physical or network side effects when this lets the actual game rule run in isolation. Keep scheduling, ownership and replication checks in the environment that controls them. When two designs are plausible, compare the same call sites, future change cost, error handling and test coverage.

## Refine a boundary without breaking callers

Map which modules own the mutable state and which merely forward operations. Follow initialization, ordinary use and teardown through real callers. Start where one policy change requires coordinated edits in unrelated systems. Write down the behavior callers rely on, including rejected operations and errors.

Measure each proposed interface by how much callers still need to know. Keep scheduling and service access outside a deterministic rule when the separation makes the rule easier to change and test. Preserve engine behavior at the integration point. Introduce a narrow compatibility path when callers cannot migrate together. Verify migrated callers before removing it.

## Implement and test

- Define the expected result independently of the implementation. Use the interface reached by real gameplay. For test-first work observe a failure for the intended reason before editing production code.
- Change only what is needed for this outcome. Exercise the operation with controlled time and state. Keep collaborators real where feasible. Substitute an unavailable engine service only at its actual boundary and label what remains unverified.
- Check a rejection or interruption that could incorrectly mutate state. Replay the operation after cleanup. Improve structure with the checks passing, then continue to the next outcome.
- Review the combined diff for accidental changes, compatibility and missed requirements. Run applicable project checks together before delivery. Never hide failures behind skips or silent fallbacks.

## Verify that the check can detect a regression

A failure caused by a broken fixture, missing module or unavailable service says little about the game rule. Repair the test setup first. When a new check unexpectedly passes, inspect the setup and actual call path. If necessary, reproduce the known failing behavior in an isolated copy and confirm the check detects it. Keep assertions tied to observable output, authority and state changes. Avoid assertions about private helper order unless ordering is itself contractual.

## Explain or transfer

For teaching, start at the user's current level. Show the decision in the project's own code, what to inspect and how to tell whether it worked. For interactive coaching let the learner predict the next observable result, then compare with what happened and explain the discrepancy.

For a longer learning request, check what the learner can already perform in their project. Choose the smallest independent operation that reveals a gap. Demonstrate it on the requested work, then have the learner trace the result across the affected tools when interactive practice is wanted. Judge progress by whether they can diagnose a changed condition and recover the result. Keep notes in the conversation unless a learning record was requested.

For a handoff, record the revision, dirty files, verified results, assumptions, unresolved decisions and next safe operation. Point to durable sources instead of copying their content. Recheck current state before resuming. Keep credentials and personal data out of the handoff.

If the same failure could recur, prefer a focused automated check. Add a project decision note only for a consequential tradeoff that future maintainers cannot infer from the change.
