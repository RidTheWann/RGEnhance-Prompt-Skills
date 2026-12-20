# Test a design decision

State the player decision or production risk in one sentence. Name the observation that would change the choice. Pick the least expensive test that can produce that observation. Skip a prototype when project evidence already settles the question.

## Isolate the experiment

Use the project's real scale, terminology and input constraints. Keep other variables stable. Put experiments outside synchronized production paths and use disposable state. When comparing alternatives, hold the starting state, camera, device and measurement method constant. Identify the limitations that prevent a conclusion from applying to a full server. Generated stand-ins from Studio's generation tools can fill art or motion in an experiment; label them as placeholders and keep them out of production until reviewed.

| Uncertainty | Build only what exposes it | Observe |
| --- | --- | --- |
| Rule or balance | An executable state transition with controlled inputs, time and randomness | Legal and rejected transitions, costs, recovery and invariants over repeated cycles |
| Movement or navigation | A playable blockout at actual avatar and camera scale | Clearance, route choice, missed turns and recovery with each supported input |
| Interface | The minimum interactive hierarchy with real constraints and localized text lengths | Focus order, reach, occlusion and reading at the smallest supported viewport |
| Combat or motion | The source rig and one authoritative action with visible contact and event times | Pose at contact, cancellation, prediction error and what the observer receives |
| Art or effects | A representative export in the actual lighting and camera setup | Silhouette, contrast, motion readability and measured cost when effects overlap |
| Multiplayer or persistence | Isolated participants, controlled delivery and disposable records | Reconciliation, replay, late join and state after interruption or retry |

## Convert evidence into a decision

Capture what happened, the strongest competing explanation and whether the observation crosses the project's criterion. If the comparison is inconclusive, choose the next measurement most likely to separate the alternatives. Ask for a preference only when a player-facing tradeoff remains unresolved.

Carry the chosen rule and a regression check into the plan. Keep the experiment isolated until any production code has been reviewed for ownership, lifetime, permissions, integration and teardown. Preserve user-authored work and remove only disposable artifacts you created when they are no longer needed.
