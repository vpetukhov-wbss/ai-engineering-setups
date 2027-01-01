---
paths:
  - "**/*.cs"
  - "**/*.razor"
  - "**/*.cshtml"
---

# Async work and cancellation

- Await I/O directly. Avoid blocking waits, wrapping async calls in `Task.Run` and unowned tasks. Limit `async void` to required event signatures with failure handling.
- Propagate cancellation while work is reversible. Separate caller disconnects, dependency timeouts and shutdown. After durable acceptance give remaining work an owner, its own scope and a bounded deadline. Reconcile uncertain commits before replay.
- Preserve sequential dependencies. Bound independent work against shared capacity. Never issue concurrent operations on one DbContext. Observe all failures and apply backpressure on full queues. A timer alone cannot guarantee durable scheduling.
- Never await inside a monitor. Release an async gate in finally only after acquiring it. Respect UI dispatch and disposal when resuming. Use `ConfigureAwait(false)` only where context capture is unnecessary.
- For fan-out, background jobs or lifecycle races use `.claude/skills/async-concurrency-review/SKILL.md`. Test faults, cancellation, ownership and recovery under controlled interleavings.
