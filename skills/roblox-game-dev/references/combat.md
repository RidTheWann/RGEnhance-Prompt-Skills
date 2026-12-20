# Combat architecture

## Resolve the design first

Read the existing action set, allowed inputs, priorities, movement rules, hit definitions, damage model, immunity, team rules, cancellation and resource costs. Define legal transitions, elapsed-time boundaries and interruptions for each action. Derive timings from project requirements. Do not import arbitrary damage values or frame counts.

## Authoritative simulation

1. Clients send intent with bounded inputs. Rate-limit before expensive work. The server identifies the player, living character, equipped state, status effects, available resources and legal transition. Reject stale, duplicated, nonfinite and out-of-order requests. Never trust client-selected damage, cooldown completion or hit lists.
2. Accept actions against a server-owned timeline. Assign an execution ID and character generation. Validate and reserve cost atomically before yielding. Use elapsed time with an explicit policy for pauses and speed changes. Detect crossed windows even when a simulation step spans both boundaries.
3. Query spatial candidates only during valid intervals. For melee, sample moving volumes between previous and current transforms and refine broad-phase overlaps. For ranged actions verify muzzle origin, direction bounds, range, obstruction and collision filters. Handle initial overlap explicitly for swept queries. Bound projectile substeps and lifetimes. Clamp any lag compensation to verified server history.
4. Resolve multipart hits to one damageable entity. Validate self, faction, invulnerability, block direction, guard windows, line of sight, target life and ownership. Deduplicate per execution, target and allowed hit window. Order simultaneous events deterministically. Apply state and damage once with no yield between validation and mutation.
5. Replicate accepted outcomes and rejection reasons to interested clients. Predict responsive cosmetics locally and reconcile by execution ID. High-rate cosmetic state such as aim direction can travel on an `UnreliableRemoteEvent`; requests and accepted outcomes stay on reliable remotes. Suppress duplicate effects when confirmation arrives. Invalidate pending work on cancellation, stun, equipment change, death, respawn and disconnect. Restore only state owned by that action.

## Verification

Test boundary ticks, interrupted attacks, rotating hit volumes, thin walls, overlapping limbs, simultaneous lethal outcomes, repeated inputs, late packets and action replay after respawn. Compare ownership, health and cost across clients. Measure query counts, worst simultaneous targets and replication fanout. Keep debug volumes and tracing gated outside production. When Studio's MCP tools are connected, drive the attack with the input tools in a playtest and read health, cost and state from the Server data model with `execute_luau`.

## Optional runtime module

[ActionClock.luau](../scripts/ActionClock.luau) is an engine-independent ModuleScript for ordered cues on a fixed-rate timeline. Use only if the project needs it. The returned constructor takes a nonnegative start time in seconds and a dense sorted array of records with a name and nonnegative relative time in the at field. Call the returned advance function with an absolute monotonic timestamp from the same clock. It returns newly due cues in input order, including ties, once. Use dot calls without self. The cancel function discards pending cues. The finished function reports exhaustion.

Keep one clock per execution. On the server construct cues from trusted definitions. Recheck execution identity before applying each returned cue, including after cancellation within the same batch. Reconstruct swept intervals when one update crosses a whole hit window. This module does not perform hit detection, network synchronization or permission checks. For retiming, drive it with accumulated logical seconds.
