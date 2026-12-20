---
name: roblox-playtest
description: "Design or run Roblox feature tests, regression suites, multiplayer checks and device performance comparisons. Verify gameplay using observations from the requested environments."
---

# Verify player behavior

Answer in the user's language. For planning alone deliver checks without changing the project. For execution, use available tools on isolated data and preserve the source project. Keep private logs, account identifiers and credentials out of reports.

## Pick the observation

Read the request, changed files and relevant tests. Identify which result the player must see, what the authoritative system must retain, and which unwanted effect would constitute failure. Derive expected results from the rules or a verified baseline. Choose the least expensive environment that can actually show each result.

| Observation | Environment and evidence | Limit |
| --- | --- | --- |
| Rule, time window, ordering or cancellation | Execute the real public module with controlled inputs and a repeatable time source | Cannot prove engine scheduling or network delivery |
| Saved data or transaction behavior | Use an isolated store with known initial state, retries and readback | Local substitutes do not prove service availability |
| Client and server agreement | Observe a server, acting client and separate observer at the same action ID | Solo playback cannot establish remote visibility |
| Art, animation or interaction | Compare the imported result at the intended viewport, input mode and camera distance | Source inspection cannot verify final rendering |
| Load and stability | Compare equivalent populations, quality levels, lifetimes and device classes | A single instantaneous rate cannot establish a trend |

When Roblox Studio's MCP tools are connected, read [Studio through MCP](references/studio-mcp.md) before using them. It covers choosing the Studio instance, what each tool may change and a loop that observes the server and client data models in a real playtest.

## Run a focused sequence

1. Record the revision, relevant unsaved edits, host, device class, starting state and capability gaps. Choose the smallest set of checks covering the requested risks.
2. Verify the normal path, then the most consequential rejected input or interruption. Check both visible feedback and absence of forbidden state changes. Include cleanup and another run after resetting state.
3. For multiplayer changes, correlate the request, server decision and each client's observation. Exercise late arrival, ownership changes or reconnects where relevant. Identify missing data separately from a confirmed disagreement.
4. For intermittent or performance issues, report the workload, sample size, spread and outliers under comparable conditions. Reuse project targets. Report measurements without inventing a pass threshold.
5. Restore temporary settings. Keep live purchases, public releases and real player data outside the test.

## Observe state changes

Identify the operation and starting state before triggering it. For brief events, connect a listener first and retain a bounded count or sequence. Disconnect on success, failure, cancellation and timeout. For persistent state, observe the specific condition until the project deadline. Check that an earlier action cannot satisfy a later test. For an absence claim, observe the entire risk interval and confirm the trigger reached the system under test.

The optional [ObserveUntil module](scripts/ObserveUntil.luau) samples persistent state. Supply a monotonic `now` clock in seconds, a nonblocking `read` returning a match boolean and sanitized detail string, and a `step` function that yields or advances the test clock within the remaining seconds. Set a finite `timeout` and a positive integer `maxSamples`. An optional nonblocking `cancelled` predicate stops obsolete work. The caller must ensure each callback returns.

Read `status`, `elapsed`, `samples` and `last`. Only `matched` confirms the condition at a sample. A `timeout` means the condition was not observed within the window. Treat `limit` and `cancelled` as incomplete observations. A sampled value cannot prove that a short-lived event never occurred.

## Verdict

Report each requirement as passed, failed, blocked or untested with its actual evidence. Link failures to a reproducible trigger, expected result and first observed mismatch. If asked to repair, use roblox-debug when present, then rerun the original failing path and adjacent behavior. Otherwise stop at the findings. Preserve unresolved host checks in a short handoff.
