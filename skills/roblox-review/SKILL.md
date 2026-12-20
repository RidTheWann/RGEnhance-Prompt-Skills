---
name: roblox-review
description: "Review Roblox changes against a brief, inspect a diff, assess architecture and evaluate release readiness. Keep the review read-only unless fixes are requested."
---

# Review game changes

Work in the user's language. Determine what the user wants reviewed and whether edits are authorized. For a branch review identify the comparison revision and common ancestor. For local work include staged, unstaged and relevant untracked files. For individual assets compare against the intended use and the supplied source. State the scope actually inspected.

## Check the requested outcome

Extract verifiable requirements and explicit exclusions from the request and project records. Trace each through the changed path and its callers. Identify missing behavior, scope additions, broken negative paths and changes to existing interactions. If no brief exists, label that limitation and assess observable regressions. Do not invent requirements.

## Check the implementation independently

Use documented project conventions and real call sites. Follow the affected player action through the systems that own it. Consider only applicable risks.

- Check server ownership of consequential state, validation, ordering, retry behavior and consistency between predicted and confirmed outcomes.
- Trace player, character and object lifetime changes through connections, pending callbacks, tasks and cached state. Check stale work after replacement.
- Compare stored formats and wire contracts against older readers. Determine what reversing a release can recover and what requires data repair.
- Inspect assets at usage scale. Check import transforms, timing, layout, interaction targets and costs against the project's own budgets.
- For architecture requests, inspect which callers must know implementation details, which rules are repeated and which changes frequently travel together. Recommend a boundary only when it removes a demonstrated dependency or localizes a rule. Compare migration cost, callers affected and available tests.

## Report actionable findings

Verify likely defects with the narrowest safe check. Lead with findings ordered by player impact, with source location, trigger, consequence, evidence and minimum remedy. Distinguish unmet requirements from implementation risks and optional preferences. Deduplicate findings that share a cause. A test that was skipped is a coverage gap, not a confirmed defect.

If no defects are substantiated, say so and identify residual risk. For requested fixes, retest the affected behavior and review the final diff. For release advice, state the decision, its evidence, monitoring signals and recovery constraints. A review alone never authorizes publishing or changing live data.
