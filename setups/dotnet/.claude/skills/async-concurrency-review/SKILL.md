---
name: async-concurrency-review
description: "Check .NET async/await, cancellation, bounded queues, worker lifetimes and UI continuations for correctness under load."
---

# Async and concurrency review

## Workflow

1. Inspect target framework, app model, callers and path-scoped async rules. Map each operation's dependencies, I/O or CPU work, owner, lifetime, cancellation source and irreversible effects. Use the relevant rules and test suggestions in `knowledge/ASYNC_AWAIT_CONCURRENCY.md`.
2. Trace the task from creation to completion, fault, timeout or cancellation. Identify unobserved work, forgotten awaits, sync-over-async, swallowed faults, blocking locks and captured request scopes. Review only unless implementation was requested.
3. For queues and fan-out use **Admission and concurrency** in `knowledge/DATA_OPERATIONS.md`. Compute capacity per request, process, replica and shared dependency.

## Decisions

- Keep dependent awaits sequential, including cursor pagination. Use `Task.WhenAll` for bounded independent work, observe all faults and specify sibling cancellation. Never run concurrent queries on one DbContext. Release an async gate in finally only after successful acquisition.
- Await I/O directly. Restrict `async void` to required event signatures with error handling. CPU offload may protect UI responsiveness. Avoid `Task.Run` for server I/O and blanket `ConfigureAwait(false)`. Check dispatcher/render context, disposal and stale results after awaits.
- Propagate cancellation while safe. After durable acceptance assign recovery to an owned worker, with its own deadline and scoped dependencies. Specify queue capacity, full policy, acknowledgement, shutdown, retry and restart behavior. Keep committed effects consistent after caller disconnect.

## Example

Three replicas × ten active requests each × eight in-flight calls per request allow up to 240 simultaneous calls without other limits. Compare with shared capacity including other callers, retries and autoscaling. A process-wide gate still multiplies across replicas. Concurrency alone cannot enforce a per-second quota.

## Verification

Use signals to hold consumers, fill a bounded waiting queue and cancel the next blocked producer. Verify the canceled item was never admitted and accepted items remain accounted for. Exercise simultaneous faults, peak active calls, scope disposal, shutdown, replay and UI navigation where applicable. Use deadlines to detect hangs instead of sleeps for ordering.

## Output

Cite file and line, failure sequence, capacity calculation, smallest remedy and tradeoffs. If editing, run focused fault/lifetime tests and applicable build. Report actual checks and gaps. Avoid speculative tuning or new packages.
