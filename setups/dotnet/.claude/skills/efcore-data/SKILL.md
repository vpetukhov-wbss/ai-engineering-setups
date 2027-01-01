---
name: efcore-data
description: "Design or review EF Core queries, concurrent writes, retries, indexes and safe database migrations."
---

# EF Core persistence

## Workflow

1. Trace the caller through its DbContext lifetime, mapping, generated SQL, constraints and migration history. Identify provider/version, isolation, retry strategy, data owner and authenticated tenant. State the invariant and allowed consistency lag.
2. Select the affected path below. Read the corresponding entries in `knowledge/EFCORE_DATABASES.md`. For competing writes or lost acknowledgements use **Stock reservation** in `knowledge/DATA_OPERATIONS.md`.
3. Compare the database guarantee to what the caller observes on success, conflict, cancellation and retry. Review only unless a change was requested.

## Decisions

- **Read.** Push filters, projection and bounds into SQL. Use a unique tie-breaker for paging. Decide tracking from update and identity needs. Inspect N+1, translation, join expansion vs split-query round trips and consistency. Justify indexes with representative plans and write cost. A 20-row read rarely needs write coordination.
- **Write.** Enforce tenant ownership, unique keys and foreign keys in the schema where applicable. For tracked edits check the original concurrency token, token renewal and conflict handling. For `ExecuteUpdate` or `ExecuteDelete` inspect explicit state/version predicates and affected rows. Reload or isolate stale tracked objects. Zero changes may mean missing, forbidden or stale. Preserve the API's disclosure policy.
- **Atomicity.** Prefer one transactional SaveChanges when sufficient. Group immediate commands and dependent writes in a local transaction. Use durable handoff and consumer deduplication for required external delivery. After uncertain commit, verify by durable operation key before retrying. Keep unresolved effects unknown.
- **Migration.** Expand compatibly, backfill in resumable batches while accounting for concurrent writes, verify counts and invariants, then contract once old readers and writers retire. Estimate locks, downtime, backup and restore needs.

## Example

Two shops compete for the last unit in one shared warehouse. Guard the decrement by tenant, warehouse, product and available quantity. Commit the winning reservation with its operation key. Replay that key after a lost response and return the recorded result without decrementing again.

## Verification

Use an isolated instance of the production engine (Testcontainers if available). Synchronize two independent contexts and connections before writing. Assert one winner, one reservation, zero remaining and another tenant unchanged from a fresh context. Check replay, rollback, migration restart and old-client compatibility as relevant. InMemory cannot prove provider behavior.

## Output

Give file and SQL evidence, invariant, failure sequence, smallest correction, tests run and gaps. Separate measured plans/timings from hypotheses.
