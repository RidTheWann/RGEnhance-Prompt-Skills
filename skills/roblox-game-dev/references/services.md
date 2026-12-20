# Persistence, economy and multiplayer services

## State and recovery

Separate durable state, session state and derived presentation. Define identity, schema version, invariants, migration ordering and compatibility with the last deployed build. Reject unknown newer formats safely. Keep inventories and balances server-owned. Never overwrite a failed load with defaults.

Use protected calls, bounded retries with backoff and jitter, request budget monitoring and coordinated autosaves. For concurrent edits use UpdateAsync with a deterministic, non-yielding callback safe to rerun. Guard session ownership with an expiring lease and a fencing version where needed. Protect pending writes during rapid rejoin. Coordinate leave and shutdown saves without duplicate writers. Use isolated test data and verify restoration before migration. Keep store names, keys and values within the limits in [Current API](current-api.md).

## Transactions

Compute price, entitlement, quantity bounds and capacity on the server. Prevent concurrent spending and reject invalid numerical inputs. Derive idempotency from trusted operation identity. For developer products centralize receipt handling in one owner: `MarketplaceService.ProcessReceipt`, which holds a single callback per server, or handlers registered with the newer `MarketplaceService:BindReceiptHandler`. Deduplicate PurchaseId and durably commit the grant with its record before reporting it granted; with ProcessReceipt that means returning PurchaseGranted, and NotProcessedYet when the grant cannot be confirmed. Prompt completion alone is insufficient. Resolve passes with `UserOwnsGamePassAsync` and handle service failure. Avoid unbounded receipt growth without losing replay protection.

For multi-key transfers design explicit recovery, durable operation state, idempotent steps and reconciliation. Do not assume atomicity across keys. Test duplicate delivery, contention, disconnect, crash between steps and restore from backup. Check current platform policy before commerce changes.

## Cross-server systems

Use MemoryStore for expiring coordination and MessagingService for best-effort notification. Persist durable results independently. Matchmaking needs lease expiry, cancellation, party integrity, backfill and retry handling. Teleport with `TeleportService:TeleportAsync` and `TeleportOptions`; [Current API](current-api.md) lists the deprecated teleport and reservation methods. Validate teleport destinations and reauthorize arrivals on the destination server. Keep access codes private and do not trust client-visible teleport data. Test service-dependent flows in an authorized isolated environment when Studio cannot simulate them.

Collect only necessary, non-sensitive analytics. Define event semantics, unique operation identity, denominators, retention and error rates before evaluating player behavior. Monitor resource sources, sinks, progression bottlenecks and unexpected grants after changes. Read tuning values that change without a release through `ConfigService`, with a safe default when the read fails.
