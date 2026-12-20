---
name: roblox-release
description: "Use for Roblox release preparation, staging, deployment checks, rollback decisions, or handing off a build between sessions. Use roblox-review for a change critique and roblox-playtest for a test run."
---

# Prepare and verify a release

Answer in the user's language. Determine whether the requested deliverable is a readiness decision, a handoff or a specific deployment action. A review or handoff grants no permission to publish, change a live store, restart servers or spend currency. Honor the exact target and scope of any authorization.

## Identify the candidate

Trace the build from source revision and local changes through generated files, imported assets, place versions and target universe. Verify ownership, permissions, moderation and configuration for the production owner. Identify any unsaved Studio edits or sync exclusions that could make the tested place differ from the deliverable. Keep test data separate from live data.

For a handoff alone, record the build, work already applied, outstanding checks, important decisions, unresolved risks and next safe operation. Link to durable records. Leave unrelated branches, temporary workspaces and local changes intact.

## Decide what can ship

1. Read the acceptance conditions, project release rules and actual diff. Identify affected devices, client and server versions, places and persistent data. Follow the [compatibility and recovery checks](references/recovery.md) for each affected boundary.
2. Gather fresh results from the final candidate. Include the run target and build for each claim. Review skipped checks, failing checks and pre-existing failures separately. Reproduce a suspected regression against the baseline before assigning its cause.
3. Verify the normal journey and the most damaging failure on isolated data. Check that the affected clients see the server's result. Confirm that retries, rejoin and cancellation leave state consistent. Use available project tests or roblox-playtest when installed.
4. State whether the evidence supports release under the project's criteria. Recommend a hold for unresolved critical failures, unproven mandatory checks or an unsafe recovery path. Identify the precise observation that would change that decision. State which lower-risk gaps remain.

## If a deployment is requested

Verify the destination, deployment owner, recovery point and stop conditions before a write. Use the project's release mechanism and smallest authorized rollout. Recheck the active version after the operation. Monitor startup, player progression, save results and affected service signals against the agreed baseline. If results diverge, stop expansion and use only authorized recovery actions. Reconcile uncertain write outcomes before retrying.

Report which versions were actually observed, player impact, remaining exposure and the next decision. A successful upload alone cannot establish that every running server or client has switched.
