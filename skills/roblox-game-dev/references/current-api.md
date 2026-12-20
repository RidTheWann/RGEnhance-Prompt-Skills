# Current engine APIs

Checked against the Roblox engine API reference and creator documentation in December 2026. The engine changes every few weeks, so treat this as a starting point: before relying on an entry, open the class in the API reference and look for a deprecated or beta label, and read Script Analysis warnings in Studio for the scripts you changed. Where an entry here and the reference disagree, follow the reference and note the date you checked.

## Use these forms

| Area | Current form | Replaces or note |
| --- | --- | --- |
| Scheduling | `task.wait`, `task.spawn`, `task.defer`, `task.delay`, `task.cancel` | The global `wait`, `spawn` and `delay`. |
| Animation | `Animator:LoadAnimation` on the `Animator` under a `Humanoid` or `AnimationController` | `Humanoid:LoadAnimation` is deprecated. |
| Physics movers | Mover constraints such as `LinearVelocity`, `AngularVelocity`, `AlignPosition`, `AlignOrientation` and `VectorForce` | `BodyVelocity` and the other body movers are deprecated. |
| Teleports | `TeleportService:TeleportAsync(placeId, players, options)` with `TeleportOptions` (`ReservedServerId`, `ServerInstanceId`, `ForcePublicServer`, `VipServerId`, teleport data through `SetTeleportData`) | `Teleport`, `TeleportToPlaceInstance`, `TeleportToPrivateServer`, `TeleportPartyAsync`, `ReserveServer` and `ReserveServerAsync` are deprecated, as are `TeleportOptions.ReservedServerAccessCode` and `ShouldReserveServer`. |
| Purchases | `MarketplaceService.ProcessReceipt`, or the newer `MarketplaceService:BindReceiptHandler(receiptType, handler, filter?)`, which returns a connection and whose handlers return a `ReceiptDecision` | `UserOwnsGamePassAsync` remains current. `GetProductInfo`, `PlayerOwnsAsset`, `PlayerOwnsBundle` and `PromptPremiumPurchase` are deprecated; use the replacement each reference page names. |
| Subscriptions | `MarketplaceService:GetUserSubscriptionStatusAsync(player, subscriptionId)` returning `IsSubscribed` and `IsRenewing` | |
| Chat | `TextChatService`, with `ChatVersion` set to `TextChatService` | The documentation describes migrating away from the legacy chat system. |
| Input | Input Action System: `InputContext` (`Enabled`, `Priority`, `Sink`), `InputAction` (`Type`; `Pressed`, `Released`, `StateChanged`) and `InputBinding` (`KeyCode`, press thresholds, `PrimaryModifier`, `UIButton`) | Suited to cross-platform controls defined once. `InputActionLabel` is in beta. |
| UI styling | `StyleSheet`, `StyleRule` with a `Selector`, `StyleLink`, `StyleDerive`, `StyleQuery` | Shared styles instead of copying properties onto each instance. |
| Live configuration | `ConfigService` with `GetConfigAsync`, `GetConfigForPlayerAsync`, `SetTestingValue` and `ClearTestingValue` | |
| Frequent updates | `UnreliableRemoteEvent` for loss-tolerant, high-rate updates | Keep committed changes on `RemoteEvent` or `RemoteFunction`. |
| Data stores | `UpdateAsync` for read-modify-write | Store, key and scope names hold up to 50 characters; one key holds up to 4,194,304 characters of data. |

## Platform changes to plan around

Roblox's creator roadmap update of September 2026 listed these as shipped: Server Authority as a full release, Studio's Luau file sync, native code generation for local scripts on Android, the Studio device simulator API, structured logging and game server logs, per-corner rounding, shadows and glows for UI, styling transitions and style queries, and mesh generation in Studio. It listed as planned, with target windows that can move: multiple client views in one playtest and an input action manager (late 2026); on-device testing, teleports inside Studio and built-in player data management with transactions and session locking (early 2027). Check the documentation for a feature's current state and setup before designing around it.

## Studio as a tool host

Studio exposes an MCP server for agents, covering script edits, Luau execution, playtests, input simulation and screen capture. The roblox-playtest skill describes its tools and safe use. Treat results from those tools as host evidence only for the place, data model and Studio session they came from.
