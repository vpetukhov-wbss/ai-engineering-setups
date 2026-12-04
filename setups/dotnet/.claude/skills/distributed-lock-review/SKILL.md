---
name: distributed-lock-review
description: "Review and design cross-instance coordination, safe distributed locks, idempotent external actions and durable background jobs in .NET."
---
# Distributed lock and idempotency review

1. Read `knowledge/DISTRIBUTED_LOCKING.md` plus repo conventions/ADRs and inspect current deployment/replica count and dependencies.
2. State the actual invariant and failure mode. Decide whether an atomic state transition, unique index, optimistic concurrency, outbox, claim/lease, keyed partition or a distributed lock solves it most simply.
3. Where a distributed lock is justified, specify Redis or PostgreSQL based on current infrastructure, lock scope/name, acquisition deadline, lease/loss behavior, downstream idempotency, fencing/conditional write, retry, monitoring and recovery.
4. Provide a flow for crash after external side effect but before database update: how does the system recover without duplicate shipment/payment/order? Treat unknown remote outcome as unknown, not as success or failure.
5. Propose negative tests with 2+ instances, disconnected provider, lease loss, stale owner, duplicate delivery, shutdown and cancellation; specify whether the scheduler is durable.
6. Only implement changes when separately requested. Never claim lock = exactly-once, never install a dependency or alter live infrastructure automatically, and report unverified assumptions clearly.
