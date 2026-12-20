# Select observations by failure

Use only the rows involved in the incident. Compare timestamps from the same clock. Across machines, use operation IDs, generation numbers and sequence order unless clock synchronization and its error are known.

| Failure | Follow the same operation through | Discriminating check |
| --- | --- | --- |
| Missing or repeated action | Input binding, client intent, server receipt, acceptance, commit, acknowledgement, presentation | Compare counts per execution and character lifetime. Inspect reconnection and retry paths at the first duplicate. |
| Players disagree | Server state version, initial snapshot, incremental updates, local view | Compare the state after a late join and after a missed update. Check whether a streamed instance disappeared while its logical state remained valid. |
| Contact and motion disagree | Clip origin and rate, playback speed, animation marker, authoritative window, rendered effect | Inspect exact boundaries and a frame that crosses the whole interval. Separate quantization, floating point cancellation and late dispatch. |
| Lost or repeated progress | Session ownership, load status, operation identity, write acknowledgement, next read | Use isolated storage. Compare committed outcomes after retries and reconnects. Preserve the first error before fallback logic runs. |
| Slowdown or growth | Server step, network queue, client frame, render cost, retained objects after cleanup | Hold concurrency constant. Compare costs before and after repeated lifetimes. Distinguish steady work, spikes and accumulation. |
| Asset changes after import | Exported units, rest pose, axes, pivot, decoded texture, imported hierarchy, runtime transform | Reopen the export in a clean scene. Identify the first stage where a measured dimension, attachment or channel changes. |
| GUI placement or visibility | Source alpha bounds, layout constraints, input region, safe area, final device size | Measure visible edges separately from canvas edges. Compare layout before and after localization and scaling. |

When Studio's MCP tools are connected, take these observations from a live playtest: new Output lines with `get_console_output`, state at a boundary with `execute_luau` in the Server or Client data model, and the player's view with `screen_capture`. Record the data model with each observation; the roblox-playtest skill describes the tools.

If a check requires a live purchase, production write or public release, isolate the decision logic and mark the live path unverified. Never initiate the live operation as a test.
