# Review AI-generated Luau

Code written by an assistant reads fluently whether or not it works, so check it against the engine and the project rather than its own explanation. Read the defects below in order: the first groups break games most often and are the cheapest to confirm.

## APIs that do not exist or are out of date

- Check every service, class, member, event and enum against the engine API reference for the project's Studio version. Generated code invents plausible names and mixes members from similar classes.
- Look for forms the current reference marks deprecated: global `wait`, `spawn` and `delay` instead of the `task` library; `Humanoid:LoadAnimation` instead of the character's `Animator`; body movers such as `BodyVelocity` instead of mover constraints; `TeleportService:Teleport`, `TeleportToPlaceInstance`, `TeleportToPrivateServer`, `TeleportPartyAsync` and `ReserveServer` instead of `TeleportAsync` with `TeleportOptions`. Chat code written for the legacy chat system should move to `TextChatService`. The roblox-game-dev skill keeps a dated list of current forms.
- In Studio, Script Analysis reports unknown globals, deprecated members and type errors. Use the project's strictness level and read every warning in changed files.

## Trust boundaries

- A remote handler receives the calling player as its first argument from the engine. Reject code that takes a player, price, damage, cooldown, position or target from the client and uses it as fact.
- Check each client value for type, range and finiteness before use. `NaN` fails every comparison, so a guard such as `if value > max then reject` lets it through; test it explicitly with `value ~= value`, and bound strings and tables by size.
- Rate-limit remotes that cost server time or grant anything, per player.
- Keep secrets, admin rules and server logic out of `ReplicatedStorage` and anything the client can read. Check admin rights by `UserId`, not by name.

## Data and purchases

- Read-modify-write on a data store belongs in `UpdateAsync` with a callback that does not yield. Wrap store calls in `pcall`, retry with backoff and keep a failed load from being overwritten by defaults.
- Check for saving on every change, a missing save on leave and on server shutdown (`game:BindToClose`), and two servers writing the same key.
- `MarketplaceService.ProcessReceipt` holds one callback per server, so a second assignment replaces the first; the newer `MarketplaceService:BindReceiptHandler` registers handlers by receipt type and returns a connection. Either way, grant once per purchase ID and report success only after the grant is saved.
- Check stored values against the data store limits: names of stores, keys and scopes up to 50 characters, and up to 4,194,304 characters of data per key.

## Lifetimes and placement

- Every connection, loop and spawned task needs an owner that ends it: a player leaving, a character respawning or an object being destroyed. Look for `while true` loops and per-player tasks with no exit.
- Bind players already in the server as well as new arrivals, and characters already spawned as well as future ones.
- `LocalPlayer` is nil on the server, a `LocalScript` does not run in server containers, and most changes a client makes to the world do not replicate. Check where each script runs.
- Expect streamed instances to be missing on the client. Use `WaitForChild` with a timeout, or react to the instance arriving, instead of assuming it exists.

## Assets, text and outside code

- Verify every asset ID the code names: generated IDs are often invented. Animations and audio play only when the experience's owner may use them.
- Filter player-written text through `TextService` before other players see it, outside of the built-in chat.
- Flag `require` by asset ID, enabling `loadstring` and HTTP calls with keys in source. Keys belong in the experience's secrets, read on the server.

## Cost

- Per-frame callbacks should not allocate tables, create raycast parameters or search the hierarchy on every frame. Cache what does not change.
- Count instances created per action and check that they are destroyed or pooled.

## Claims and scope

- Compare the change with the request: unrequested features, renamed public functions, deleted comments and reformatting all hide defects.
- Treat statements such as "tested" or "works in Studio" as unverified until a test, log or capture shows it. Run the narrowest check that would fail if the claim were false.
