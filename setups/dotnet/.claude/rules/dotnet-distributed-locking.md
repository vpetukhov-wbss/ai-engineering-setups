---
paths:
  - "**/*.cs"
  - "**/*.csproj"
  - "**/compose*.yaml"
  - "**/docker-compose*.yml"
---
# Distributed locking and cross-instance correctness
- Inspect `knowledge/DISTRIBUTED_LOCKING.md` before changing coordination, scheduled jobs, order/stock/payment dispatch, startup seeding or distributed work.
- `SemaphoreSlim` and `lock` are process-local. Never rely on them for cross-instance exclusivity.
- Prefer unique constraints, conditional writes, optimistic concurrency, durable job claims/outbox and remote idempotency to distributed locks when those solve the actual invariant.
- Distributed lock is a best-effort concurrency coordinator, **not exactly-once**; even if acquired, verify state, protect final writes against stale owners and handle lock loss.
- Choose Redis vs PostgreSQL only after reviewing existing infrastructure, failover, session vs transaction pooling and operational costs.
- Use bounded resource-scoped lock keys including authenticated tenant context, explicit acquire timeout, owned handle disposal, cancellation/loss observation and metrics.
- For non-idempotent external side effects, require a stable downstream idempotency key and durable state/compensation plan. Never hold a long database transaction across remote HTTP just to serialize work.
- Test on 2+ instances, lock expiry/connection failure and crash-between-HTTP-and-DB scenarios.
- Do not add DistributedLock packages or any Redis service without an approved project-specific decision.
