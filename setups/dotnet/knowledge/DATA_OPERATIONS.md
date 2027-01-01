# Data operations under retries, contention and load

Read the section named in the active skill. Examples are independent review fixtures. Adapt the provider, schema, runtime and test framework to the repository. Use synthetic data, a local test server and isolated storage. Never replay requests against a live provider for these checks.

## Stock reservation

**Rule.** The same warehouse can serve several shops in one tenant. Every accepted one-unit reservation consumes one available unit. Two different requests may compete. A replay of one request must preserve its first result.

**Before the write.** Authenticate and authorize the actor for this warehouse. Enforce a unique stock row per tenant, warehouse and product, nonnegative quantity, and tenant-consistent references. Use a unique operation record per tenant, authorized caller scope, command and request key. Bind it to normalized input. Authorize reads of previously recorded results.

**One transaction attempt.** In a fresh context start a provider-supported transaction. Insert the operation row first and flush it under its unique constraint. A duplicate-key violation on this specific constraint ends this attempt. Roll back, dispose the context and consult the authoritative operation record. Never classify unrelated constraint errors as duplicates.

For a relational provider supporting EF Core bulk updates, the following fragment runs **inside** that transaction, before recording the outcome. Here the stock version is an application-managed integer. An update that increments a database-generated rowversion directly would be wrong.

```csharp
var changed = await db.Stocks
    .Where(s => s.TenantId == tenantId && s.WarehouseId == warehouseId
             && s.ProductId == productId && s.Available >= 1)
    .ExecuteUpdateAsync(setters => setters
        .SetProperty(s => s.Available, s => s.Available - 1)
        .SetProperty(s => s.Version, s => s.Version + 1), ct);

if (changed == 1)
{
    db.Reservations.Add(reservation);
    operation.Result = "reserved";
}
else if (changed == 0)
{
    operation.Result = "unavailable";
}
else
{
    throw new InvalidOperationException("Stock key is not unique.");
}

await db.SaveChangesAsync(ct);
await transaction.CommitAsync(ct);
```

Here `operation` is tracked, `reservation` has the operation ID and a unique constraint on it, and stock is **not** tracked. The operation row also needs the reservation identifier and any other fields required to reconstruct a response. Persist required outbox records in this transaction. Dispose an uncommitted transaction on error. Keep external delivery outside it.

This command permits any current version with enough stock. For **edit the exact version I saw**, additionally match the original version in SQL or use tracked SaveChanges with a configured concurrency token. On conflict, refetch authorized state and apply the product's merge or rejection policy. Never overwrite another editor's changes by blindly retrying.

| Observation | Action |
| --- | --- |
| Same key, same normalized input and recorded outcome | Return the authorized saved result, even if current stock has changed. |
| Same key with different intent | Reject as a key conflict. Avoid returning another actor's data. |
| Commit acknowledgement lost | Check the durable record from a fresh connection using a bounded recovery budget. A stale replica or failed lookup cannot establish rollback. Keep the outcome unknown until resolved. |
| Known rolled-back transient failure | Retry the full transaction within policy, with the original operation key. Integrate with the provider's execution strategy when enabled. |

**Proof.** Prepare one unit and two authorized callers with different keys. Gate two independent connections before their writes. Release both, account for isolation-specific serialization failures and inspect committed state from a third context. Expect one reservation and zero available. Lose the successful response and replay its key, then try changing the product with the same key. Assert one business effect and no modifications to a control tenant. Inject a failure after the decrement and before SaveChanges to demonstrate rollback.

**Migration variation.** To add a required warehouse identifier to existing rows, first add a nullable column and compatible writes. Backfill deterministically in bounded key ranges with restart checkpoints. During mixed deployment reconcile rows written by older clients. Verify no ambiguous ownership or missing references. Retire incompatible writers before enforcing the constraint and preserve a rollback path until the old representation can be removed.

## Lease takeover

**Rule.** One immutable dispatch intent has one stable provider operation ID, even after takeover. Each claim receives a new generation. A destination that checks only `status = 'ready'` cannot tell an old worker from a current one.

**Prerequisites.** Persist the intent and immutable payload in the same commit as the business transition. Make the operation ID unique in the provider's namespace and the business deduplication key unique within its tenant. Initialize `generation` to zero, never reset it or reuse the operation ID. The following PostgreSQL example assumes the provider enforces atomic deduplication across concurrent requests for the entire retry window. Bind all parameters. Set a finite statement and lock deadline.

**Claim.** Run this single statement in a short transaction with the database clock. Supply a positive, bounded lease duration. Use only a returned, committed claim. If no row is returned, skip the send. If claim commit is uncertain, reconcile ownership before proceeding.

```sql
UPDATE dispatch
SET state = 'sending', owner_id = $3, generation = generation + 1,
    lease_until = clock_timestamp() + $4::interval
WHERE tenant_id = $1 AND operation_id = $2
  AND (state = 'ready' OR (state = 'sending' AND lease_until <= clock_timestamp()))
RETURNING operation_id, generation, lease_until, payload;
```

**Send or reconcile.** Check remaining lease time, stop on loss and pass the same operation ID and payload to the carrier. Use a separate bounded worker deadline. On takeover, look up the prior outcome first if supported. Reuse a confirmed receipt. Replay only under the verified provider contract. A new generation is never the external deduplication key.

**Finalize.** On provider-confirmed success use a separate short transaction. Bind `$4` to the generation returned by this claim, and `$5` to the confirmed provider receipt.

```sql
UPDATE dispatch
SET state = 'sent', provider_receipt = $5, owner_id = NULL, lease_until = NULL
WHERE tenant_id = $1 AND operation_id = $2 AND owner_id = $3
  AND generation = $4 AND state = 'sending' AND lease_until > clock_timestamp()
RETURNING operation_id;
```

One committed row confirms local completion. Zero rows mean this worker cannot finalize. Reconcile under current ownership without rewriting the row unconditionally. Use equivalent ownership guards on renewals, failures and explicit release. If another resource must reject old generations, it must persist and check the fencing token atomically in that resource's scope.

**No reliable provider deduplication.** Disable automatic resend of expired sends. Route them and uncertain responses to a reconciliation state. Investigate with the provider or an authorized operator before any new send. Database fencing cannot recall an in-flight HTTP request.

**Proof.** Freeze A after the carrier accepts generation 7. Expire its lease in the fixture, let B claim 8 and obtain the same receipt. Resume A before and after B commits. Assert zero final writes by A and one carrier effect. Separately return a job to Ready, reclaim it using the same worker ID and verify that the old generation still fails. Record attempts separately from successful business effects.

## Admission and concurrency

Compute the sum of peak in-flight work per process across all replicas. For three identical processes, ten requests per process and eight calls each, the unconstrained bound is 240. A shared gate of 12 per process reduces that workload to at most 36 concurrent calls, assuming every call crosses the gate. Check other workers, hedged requests, scaling and the dependency's separate rate quota.

For replaceable refresh hints, dropping stale work may be acceptable if counted and documented. For required jobs, acknowledge only after a durable handoff. An in-memory channel can notify a worker of committed jobs while a durable scan recovers missed signals.

**Deterministic full-queue test.** This xUnit-style example has no consumer until cancellation finishes. In waiting mode, a successful write means admission to this channel only.

```csharp
var queue = Channel.CreateBounded<int>(new BoundedChannelOptions(1)
{
    FullMode = BoundedChannelFullMode.Wait
});
await queue.Writer.WriteAsync(1);
using var caller = new CancellationTokenSource();
var pending = queue.Writer.WriteAsync(2, caller.Token).AsTask();
Assert.False(pending.IsCompleted);

caller.Cancel();
await Assert.ThrowsAnyAsync<OperationCanceledException>(() => pending);
queue.Writer.Complete();
Assert.True(queue.Reader.TryRead(out var first));
Assert.Equal(1, first);
Assert.False(queue.Reader.TryRead(out _));
await queue.Reader.Completion;
```

Bound the test with the test runner's timeout. Also exercise the opposite order, where the write succeeds before cancellation. Count the admitted item once. Stop accepting new work on shutdown, drain until the deadline and recover unfinished durable jobs on restart. Keep waiting producers bounded too.

## Released consumer

Run the shipped client's request builder and deserializer against a candidate test endpoint. Retain the old serializer configuration, generated DTO and defaults, including its treatment of unknown fields. Here the fixture creates a 12.50 EUR order and the old DTO exposes Total and Currency.

```csharp
using var response = await testClient.SendAsync(oldRequest, ct);
Assert.Equal(HttpStatusCode.OK, response.StatusCode);
var json = await response.Content.ReadAsStringAsync(ct);
var order = JsonSerializer.Deserialize<ReleasedOrder>(json, releasedOptions);
Assert.NotNull(order);
Assert.Equal(12.50m, order.Total);
Assert.Equal("EUR", order.Currency);
```

If the old contract requires the wire field, assert its presence with the exact published spelling as well. A missing decimal may silently default to zero. A changed monetary unit can preserve the entire schema while multiplying the apparent price by 100. An optional field can still break a strict reader. Test new-client/old-server behavior if rollback or staggered deployment requires it. Record fixture version, request, status, Content-Type, relevant headers and sanitized response.

## Comparable load

Example only, with 10,000 attempts in each equal-duration run, no retries and no errors except timeouts.

| Metric | Baseline | Candidate |
| --- | ---: | ---: |
| Successful responses | 9,990 | 9,200 |
| Timeouts | 10 | 800 |
| Successful response p95 | 800 ms | 500 ms |

The candidate completes 790 fewer requests. If the agreed timeout budget is 1%, 8% fails even with a better success percentile. Report service latency, end-to-end deadline attainment and logical operations separately from attempts. Include dropped arrivals and client-side queueing. A load driver that waits for replies before sending more can unintentionally lower offered load during a slowdown.

Repeat the comparison with fixed data, concurrency, arrival shape, deadlines and warm-up. Isolate cold startup as a separate experiment. Trace slow and failed requests across the same stages. Check resource saturation and correctness before selecting a change.

## References

Checked 2027-01-01. Verify availability against installed versions before applying snippets.

- Microsoft Learn — [EF Core bulk updates and concurrency](https://learn.microsoft.com/en-us/ef/core/saving/execute-insert-update-delete), [connection resiliency and commit failure](https://learn.microsoft.com/en-us/ef/core/miscellaneous/connection-resiliency).
- PostgreSQL — [date and time functions](https://www.postgresql.org/docs/current/functions-datetime.html).
- Microsoft Learn — [channels and full modes](https://learn.microsoft.com/en-us/dotnet/core/extensions/channels), [unmapped JSON members](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/missing-members), [API design](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-design).
