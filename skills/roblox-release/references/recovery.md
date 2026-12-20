# Compatibility and recovery checks

Start with the last known working version and actual restore mechanism. Identify the person or process authorized to trigger recovery. Establish the signal, observation window and stopping condition from existing service targets or release decisions. If measurements lack a baseline, state the uncertainty.

## Overlapping builds

- Trace each place a player can enter or teleport into. Determine which versions can coexist during rollout. Check both directions of each changed message and the behavior when optional data is absent.
- Identify the oldest writer and reader still active. Verify a round trip through old and new readers on disposable copies. Detect dropped fields, reset defaults, duplicated grants and stale ownership. A successful read alone cannot establish that a later save preserves newer fields.
- Introduce compatible readers before enabling new writers. Delay destructive cleanup until the older writers have drained and recovery no longer depends on them. Identify the point beyond which restoring code would make data less safe.
- For pending operations, use a durable operation identity and read back the authoritative result. Reconcile retries across server transitions. Never use a production purchase to test the flow.

## Assets and configuration

Check the dependency chain from the source asset to the imported ID, owning group, referenced place and running client. Verify access with the intended audience and a fresh load. Check delayed or failed loading and measure fallback behavior. Keep the previously working asset and configuration reachable until the rollout is accepted.

## When a signal deteriorates

Pause further rollout. Distinguish an unavailable service from a defect in the candidate using the same workload and observation window. Identify which players and versions are exposed. Preserve sanitized evidence.

Choose the smallest safe containment action. Evaluate disabling the feature, restoring a known place version and deploying a compatible repair against the current data format. A place version saved by an agent through Studio's `save_place` is not published; publishing remains its own authorized step. Treat data restoration as a separate decision requiring its own authorization and verification. After recovery, check the active build, a fresh session, pending operations, save readback and the original trigger. Record what remains irreversible.
