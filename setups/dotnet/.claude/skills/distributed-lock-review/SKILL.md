---
name: distributed-lock-review
description: "Review distributed locks, lease expiry, worker takeover and idempotent external effects."
---

# Cross-instance correctness

## Workflow

1. Inspect ADRs, replica topology, scheduler durability, storage, retry layers and external contracts. Name the invariant, contention key, acceptable overlap and recovery objective. Review only unless changes are requested.
2. Consult the selection ladder and provider tradeoffs in `knowledge/DISTRIBUTED_LOCKING.md`. Use **Lease takeover** in `knowledge/DATA_OPERATIONS.md` for the versioned flow.
3. Trace two workers through acquisition, pause, takeover, external call, persistence and recovery. Identify who actually rejects a stale write at each destination.

## Decisions

- Use a tenant-scoped unique constraint for a unique order number, conditional transition or optimistic version for competing edits, and durable claims or keyed partitions for worker ownership. Persist a schedule if missed runs matter. A local semaphore cannot coordinate replicas.
- When overlap remains expensive, weigh existing Redis lease/failover behavior against PostgreSQL lock scope, physical connection lifetime and pooling. Specify a bounded tenant/resource key, acquisition deadline, busy policy, renewal, loss cancellation, safe release and recovery. Avoid holding a DB transaction over remote I/O.
- Commit a durable operation ID and immutable intent before sending. Keep that ID stable across attempts. Increment a separate ownership generation on takeover. Condition every completion on current ownership and valid lease. Downstream deduplication or fencing must be enforced by the destination. A lock cannot guarantee exactly-once effects.

## Example

A pauses at generation 7. B takes over at 8, then the job returns to Ready. A's final update must affect zero rows even if the status matches again. If a carrier may have accepted the shipment, reconcile by operation ID. Without a reliable replay contract or conclusive status, retain unknown outcome for investigation.

## Verification

Use two isolated instances. Test same and distinct keys, tenant isolation, duplicate delivery, lease expiry, disconnected provider, cancellation, release failure, shutdown and crash after remote acceptance. Assert persisted state and actual logical effects independently. Measure wait, loss, conflict and recovery without sensitive labels.

## Output

Report the decision, rejected alternatives, ownership timeline, failure/recovery matrix, tests and unresolved assumptions. Do not install dependencies or alter live infrastructure during review.
