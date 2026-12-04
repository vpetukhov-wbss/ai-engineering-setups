# Distributed locking in .NET: correctness first

> Applied synthesis (2026-12-04) of Anton Martyniuk's **Distributed Locking in .NET** (email/newsletter and public article). Original project-specific guidance; not a redistribution of the newsletter.
> Source: https://antondevtips.com/blog/distributed-locking-in-dotnet

## Why this matters

`lock` and `SemaphoreSlim` serialize **within one process**. Two replicas behind a load balancer have separate in-memory locks. A payment, order dispatch, inventory reservation or scheduled background job may run twice after horizontal scaling even if single-instance tests always pass.

A shared lock on a resource key (`orders:{tenantId}:{orderId}`, `jobs:report`) can prevent overlapping work across processes. **It does not guarantee exactly-once effects**, nor does it protect against the same action repeated after the lock is released, lock expiry, process suspension, failover or network partition. Write *correctness* into database constraints, conditional transitions and idempotent downstream effects; use locks primarily to reduce concurrent contention.

## Selection ladder: smallest safe tool wins

| Problem | Prefer | When to consider distributed lock |
| --- | --- | --- |
| One row must change status once | Conditional atomic SQL / `ExecuteUpdateAsync` where state still matches | Only if slow cross-system work requires reservation before change |
| An external request must not run twice | Stable idempotency key at the external API + durable outbox/inbox or execution record | To reduce overlapping dispatch attempts, never as sole guarantee |
| Unique order/reference | Unique index or constraint | No lock needed for uniqueness |
| Rare concurrent edits | Optimistic concurrency token / version check | Only if retries are costly and can't safely be delayed |
| Multiple workers claiming DB jobs | `FOR UPDATE SKIP LOCKED` + leasing/retry/claim state | Shared singleton job or cross-system coordinator may benefit |
| Exactly one leader performs a best-effort batch | Distributed lock with bounded acquisition | Yes, but durable schedule and safe resume are separate concerns |
| Exactly one run at 02:00 across restarts | Persisted scheduler/job ledger with identity and lease | Lock alone is not a schedule |
| Single instance only, no scale-out | `SemaphoreSlim` may suffice | Do not add distributed dependencies speculatively |

## Redis vs PostgreSQL

- **Redis** is useful if already deployed and highly available for ephemeral coordination. A Redis lease may expire even while a process believes it still owns the lock; renewal and failover cannot remove every failure mode. Redis RedLock changes failure tradeoffs but does not replace fencing or idempotency.
- **PostgreSQL advisory locks** work without adding Redis. Session locks bind to a physical DB session/connection; transaction-pooling proxies such as PgBouncer can make session ownership invalid. For transaction pooling, assess transaction-scoped advisory locks or a dedicated direct session. Review pool starvation and connection usage.
- **DistributedLock** (community-maintained .NET library, https://github.com/madelson/DistributedLock) provides `IDistributedLockProvider` and Redis/PostgreSQL providers. Check current API/versions, maintenance and licenses against the target application before installing. Do not copy package-version strings from an old article without verification.

## Critical execution sequence

1. Build a **bounded and deterministic lock name**, including authenticated tenant/resource scope. Hash untrusted/long names; do not let callers select a global lock namespace.
2. Acquire with explicit timeout or try once (`TimeSpan.Zero`) when "skip while busy" is acceptable.
3. Re-read state **inside** the lock. A lock doesn't make an already-completed operation valid to repeat.
4. For external side effects, persist a durable idempotency/execution marker **before** calling external systems, and use an idempotency key the external provider recognizes whenever possible. A DB commit and a remote HTTP side effect are not atomic.
5. Link `HandleLostToken` with request/shutdown cancellation for long work. Stop before further side effects when ownership is lost; remember non-cooperative remote operations may still finish.
6. Use optimistic version or conditional database transition (and, where required, monotonic fencing tokens) so a stale holder cannot overwrite a newer owner's state.
7. Release with `await using` and account for acquire/release failures; some releases after connection loss throw. Put worker-level error handling around the loop.
8. Emit lock-wait, acquired, busy, lost, duration and conflict metrics without leaking tenant/resource IDs as unbounded labels.

## Example: one work item at a time (illustrative)

```csharp
public async Task<DispatchResult> DispatchAsync(
    Guid tenantId, Guid shipmentId, CancellationToken cancellationToken)
{
    var lockName = $"shipments:{tenantId:N}:{shipmentId:N}";
    await using var handle = await lockProvider.TryAcquireLockAsync(
        lockName, TimeSpan.Zero, cancellationToken);

    if (handle is null)
        return DispatchResult.Busy();

    using var linked = CancellationTokenSource.CreateLinkedTokenSource(
        cancellationToken, handle.HandleLostToken);

    var shipment = await db.Shipments
        .SingleAsync(s => s.TenantId == tenantId && s.Id == shipmentId, linked.Token);

    if (shipment.Status != ShipmentStatus.Ready)
        return DispatchResult.AlreadyHandled();

    // Prefer a durable claim/idempotency record and an outbox message here.
    // NEVER claim this lock alone guarantees that an external carrier
    // will be invoked exactly once.
    await dispatchService.DispatchIdempotentlyAsync(shipment, linked.Token);

    var changed = await db.Shipments
        .Where(s => s.Id == shipmentId && s.TenantId == tenantId
            && s.Status == ShipmentStatus.Ready)
        .ExecuteUpdateAsync(s => s
            .SetProperty(x => x.Status, ShipmentStatus.Dispatched),
            linked.Token);

    return changed == 1
        ? DispatchResult.Success()
        : DispatchResult.ConcurrentChange();
}
```

This snippet is **not a complete exactly-once solution**: failure between remote dispatch and DB update can repeat the carrier action. The service must persist a stable idempotency key and use a durable state machine/outbox or compensate safely. The example also assumes the database object is request-scoped and the target provider supports loss-token monitoring; verify the concrete APIs.

## Special cases

- Hosted services start on **every replica**. Give a best-effort shared job a named lock, but persist schedules and work checkpoints if missing a run matters.
- Startup migration/seeding should normally be a dedicated one-shot deployment step. EF Core 9+ has migration locking for concurrent migrations, but **custom seeding and arbitrary bootstrapping** still need their own idempotency/coordination strategy.
- If an HTTP request is cancelled while holding a lock, ensure background/external effects cannot silently continue without supervision.
- Two different resource IDs should run concurrently; don't use one global lock where a per-resource key is sufficient.
- Do not share a single `DbContext` across concurrent tasks; read `ASYNC_AWAIT_CONCURRENCY.md`.

## Test matrix (two instances minimum)

- Two replicas submit the same shipment concurrently; verify at-most-one successful state transition and only one external **idempotency key**.
- Different shipment IDs can proceed independently; different tenants do not block incorrectly or share keys.
- Crash the leader after the external call but before the DB save; retry must not duplicate business side effects.
- Kill Redis/Postgres lock connection while work is in flight; assert cancellation, conditional write/fencing and eventual recovery.
- Simulate lease timeout, provider failover, acquire timeout, stale holder and release exception.
- Run a scheduled job on two replicas and restart one while jobs run; ensure no lost or duplicated durable work.
- Assert metrics without sensitive/key data. Record observed failure handling and rollback.

## Decision record
Document choice of *no lock / unique index / optimistic concurrency / DB claim / distributed lock*, scope and failure modes, chosen provider and availability, idempotency contract, lock-loss behavior, test results and exit/rollback. Do not install a new coordination service for an unmeasured problem.

## Source and verification
- Anton Martyniuk, [Distributed Locking in .NET](https://antondevtips.com/blog/distributed-locking-in-dotnet), newsletter 2026-12-04.
- [DistributedLock library](https://github.com/madelson/DistributedLock) (check supported providers and release docs for your version).
- [PostgreSQL explicit locking / advisory locks](https://www.postgresql.org/docs/current/explicit-locking.html).
- [Microsoft EF Core concurrency handling](https://learn.microsoft.com/en-us/ef/core/saving/concurrency).
- [Microsoft hosted services](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/host/hosted-services).
