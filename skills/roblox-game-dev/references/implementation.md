# Deliver a feature in verifiable increments

## Establish the contract

Read the project instructions, terminology, decisions and tests that govern the changed behavior. Check for an existing implementation. Reconcile differences between the requested outcome and current code. Resolve accessible facts directly. Reserve questions for decisions that affect correctness, compatibility or the player's experience.

For a large change, list the outcomes that depend on other outcomes. Choose an unblocked player-visible action and follow it through every affected system. For a migration, support both formats until the old callers have been accounted for. Respect the owner's rollout policy.

## Choose an interface

Identify what a caller needs to know about the operation, including units, lifetime, authority, failure and retry. Keep the rule with the state it protects. A module earns its place when it removes repeated decisions from callers. Avoid creating wrappers around single operations without a demonstrated need.

Separate decisions from physical or network side effects when this lets the actual game rule run in isolation. Keep scheduling, ownership and replication checks in the environment that controls them. When two designs are plausible, compare the same call sites, future change cost, error handling and test coverage.

## Implement and test

- Define the expected result independently of the implementation. Use the interface reached by real gameplay. For test-first work observe a failure for the intended reason before editing production code.
- Change only what is needed for this outcome. Exercise the operation with controlled time and state. Keep collaborators real where feasible. Substitute an unavailable engine service only at its actual boundary and label what remains unverified.
- Check a rejection or interruption that could incorrectly mutate state. Replay the operation after cleanup. Improve structure with the checks passing, then continue to the next outcome.
- Review the combined diff for accidental changes, compatibility and missed requirements. Run applicable project checks together before delivery. Never hide failures behind skips or silent fallbacks.

## Explain or transfer

For teaching, start at the user's current level. Show the decision in the project's own code, what to inspect and how to tell whether it worked. For interactive coaching let the learner predict the next observable result, then compare with what happened and explain the discrepancy.

For a handoff, record the revision, dirty files, verified results, assumptions, unresolved decisions and next safe operation. Point to durable sources instead of copying their content. Recheck current state before resuming. Keep credentials and personal data out of the handoff.

If the same failure could recur, prefer a focused automated check. Add a project decision note only for a consequential tradeoff that future maintainers cannot infer from the change.
