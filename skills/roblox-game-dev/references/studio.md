# Roblox Studio and Luau

## Establish the project boundary

1. Locate the place source, source-to-instance mappings, package lockfiles, toolchain and test conventions. Determine which side owns each subtree. Inspect sync changes in a copy before allowing a mapping to replace Studio-only objects. Keep generated files outside source globs.
2. Trace data from input to authoritative state to presentation. Identify each script's instance class, parent, RunContext, startup dependency and teardown owner. Keep secrets and server logic in server-only containers. Replicated modules are readable by clients and have separate state per execution environment.
3. Match existing initialization order. Use typed module boundaries with explicit dependencies and deterministic teardown. Avoid cyclic requires, yielding at module import and unbounded WaitForChild on optional or streamed descendants. Distinguish failure to replicate from delayed streaming. Check members against [Current API](current-api.md) and read Script Analysis warnings in changed scripts.
4. Put persistent player controllers in an appropriate player lifetime and character bindings in a character lifetime. Bind both existing and newly joined players without duplicate initialization. On respawn, remove old tracks, actions, connections, effects and pending callbacks. Check generation tokens after yields.

## Network and physics

- Define direction, payload shape, permissions, payload bounds, frequency, ordering, retry policy and owner for each remote. Derive caller identity from the server callback. Reject malformed, nonfinite and out-of-scope values before expensive queries. Validate instances by ancestry and authorization.
- Use reliable messages for committed changes. Send transient updates through `UnreliableRemoteEvent` only when loss and reordering are acceptable. Send an initial snapshot and versioned changes for late joiners. Bound buffers and request a resync on gaps. Avoid server waits on client responses.
- Inspect assembly roots, mass, anchored parts, joints, collision groups, CanQuery and network ownership together. Use a server-observed state history for sensitive movement decisions. A client-owned assembly alone is insufficient evidence. Distinguish physics simulation from rendering when choosing RunService phases. Scale rates by elapsed seconds.
- With streaming, handle instances appearing, disappearing and returning. Keep identifiers independent of streamed references. Clean up CollectionService listeners on removal. Avoid persistent streaming for large unrelated regions.

## Diagnose and verify

Reproduce with a clean server and multiple clients. Inspect Output and Explorer separately on server and client. Find the first divergent state or missed signal. Log bounded IDs and timestamps at that boundary. Verify with delayed replication, rejoin, character reset and object destruction during work. For a synchronized project, validate a build into a temporary destination and inspect the mapped services. Compilation alone cannot validate runtime placement. When Studio's MCP tools are connected, run the same checks in a live playtest: query the Server and Client data models separately with `execute_luau` and read new errors with `get_console_output`. The roblox-playtest skill describes the tools and what each may change.
