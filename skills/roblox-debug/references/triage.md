# Triage reports and intermittent failures

## Sort the work

Read the affected build, player impact, affected population, recurrence, possible data loss and available recovery path. Prioritize irreversible harm and blocked progression. Separate severity from confidence. A rare report with little evidence can still justify investigating a serious risk first.

Cluster reports by the first shared failing boundary. Where server logs carry structured fields, filter by build, place version and operation ID before reading free text. Keep similar symptoms separate when their triggers or state transitions disagree. Check the active revision for an existing correction. Identify the next action for each group, the evidence it needs and any work that can proceed independently. Keep reports local unless asked to update a tracker.

## Find state left behind

If a check fails only after other work, replay the original order with the same clock, random seed, startup state and device. Verify the failing check alone in a clean session. Narrow the preceding sequence while keeping its order and retaining the failing check at the end. Confirm the shortest reproducing sequence again from a clean start.

Compare state before and after each lifetime. Look for active connections, unfinished requests, reused tables, retained instances, input bindings, animation tracks and changed test settings. Check teardown on cancellation as well as success. Run the sequence in both orders after the repair.

## Learn from a recurrence

Reconstruct only the transitions needed to explain the failure. Compare the intended decision, the first incorrect observation and the later visible symptom. Find the earliest inexpensive check that would have revealed the problem. Prefer a regression test or ownership fix over another instruction to remember. Preserve a concise recovery note only when the remaining risk needs an operator decision.

Use sanitized identifiers and bounded observations. Avoid raw session transcripts, access tokens, private asset locations and player identifiers in reports.
