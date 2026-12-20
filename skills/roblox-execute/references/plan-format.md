# Check a structured plan

Run `node check_plan.mjs FILE` from the skill's scripts directory. The [checker](../scripts/check_plan.mjs) reads one UTF-8 JSON object. It never executes the plan, inspects the project, contacts a service or edits a file. All fields are required unless marked optional. Use unique JSON keys and trimmed, nonempty strings. Unknown fields are rejected.

## Input

| Field | Meaning |
| --- | --- |
| `revision` | Identifier for the build under test, including relevant unsaved changes, assets and configuration. Change it when any of those inputs change. |
| `requirements` | Nonempty array of objects with a unique `id`, observable `expect` and exact `environment` label. Split observations requiring different environments. |
| `tasks` | Nonempty array of work items. Order controls display and breaks ties in `waves` and `next`. |

Use ASCII letters, digits, dots, underscores or hyphens in IDs. Start with an ASCII letter or digit. IDs are case sensitive. Each list of keys must be free of duplicates.

| Task field | Meaning |
| --- | --- |
| `id`, `outcome` | Unique task ID and its observable result. |
| `needs` | Array of direct prerequisite task IDs, empty for an independent task. |
| `writes` | Array of shared resource keys, empty for read-only work. Use one canonical lowercase ID per path segment, joined by forward slashes. Include shared state outside the filesystem. |
| `checks` | Nonempty array of requirement IDs. Every requirement must appear on at least one task. |
| `status` | Optional. One of `pending` (default), `active`, `blocked`, `done`. |
| `reason` | Required for a blocked task, otherwise optional. Name the condition preventing progress. |
| `evidence` | Optional array of observations. Keep at most one current observation per assigned check per task. |

An observation contains `check` (requirement ID), `revision`, `environment`, `result` and `observed`. Use `pass`, `fail`, `blocked` or `skipped` for the result. Include the actual measurement or observation and a reproducible check location in `observed`. Exclude private data.

## Read the report

Use `--revision BUILD` to compare observations against a build selected independently of the file. Without this option the checker uses the plan's revision. Supply a new identifier after edits and rerun the checks. Never relabel an old run.

- `ready` and `active` contain pending and in-progress tasks with verified prerequisites. A `conflicts` entry identifies intersecting write scopes among ready tasks and all declared active writers. Equal keys and parent paths overlap. Resolve aliases manually before scheduling.
- `blocked` gives explicit reasons. `waiting` names unverified prerequisites. A completed task may return to waiting if an earlier result expires.
- `recheck` explains missing, stale, mismatched or unsuccessful observations on otherwise eligible completed tasks.
- `waves` lists the remaining work as batches to run in order. A task appears after every batch holding one of its unverified prerequisites, and tasks in one batch have no overlapping write scopes. Within a dependency level, active tasks come first, then the tasks the most remaining work depends on. Blocked tasks and everything that depends on them are left out until the blocker is resolved. Completed tasks awaiting a recheck are included.
- `next` names one task to start now: a ready task, or a completed task to recheck, whose prerequisites are verified and whose write scopes do not overlap an active task. Among those it picks the one the most remaining work depends on, directly or through other tasks, not counting work held by a blocked task. It is `null` when nothing can start. Treat it as a proposal and weigh it against risk and open decisions.
- `verified` requires a done status, verified prerequisites and a passing observation in the required environment on the selected revision for every assigned check. `complete` requires every task to qualify. Inspect the evidence yourself. The checker cannot establish whether an observation is true or meets its expectation.

A valid report exits with status 0. Add `--complete` to exit with status 1 on unfinished work. Invalid arguments, unreadable input and invalid plans exit with status 2.
