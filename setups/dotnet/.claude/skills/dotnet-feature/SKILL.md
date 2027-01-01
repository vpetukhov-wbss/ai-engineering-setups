---
name: dotnet-feature
description: "Implement a .NET feature or endpoint with domain rules, persistence, recovery and tests."
---

# Implement a focused .NET feature

## Workflow

1. Read the nearest use case, callers, DTOs, mappings, tests and applicable ADR. Check the pinned SDK, language, provider and build commands.
2. Translate the acceptance criteria into observable success and forbidden effects. Write behavior tests before or alongside the change.
3. Trace the smallest slice. Bind a narrow transport model, validate input, derive the actor and tenant from trusted context, authorize the resource, apply the domain rule, persist, then map stable response and error contracts. Separate public types into files.
4. Keep I/O asynchronous. Pass the caller's cancellation token through reversible work. Identify the last safe cancellation point and the owner of every required effect after it. Read the cancellation guidance in `knowledge/DOTNET_CSHARP.md` and **Commit outcomes** in `knowledge/APPLICATION_DECISIONS.md` for writes.

## Decisions

- A computed read field needs projection and client compatibility checks. Keep the existing data access convention. Avoid a new transaction, mediator or repository for that change.
- For writes, enforce uniqueness and concurrency in the store. Scope replay keys to authenticated ownership and operation. Compare payloads and reauthorize before returning a stored result.
- If a committed change requires an external message, atomically persist the obligation with the change, then use a worker with its own deadline and idempotent delivery. Avoid detached request tasks. A timeout during commit leaves the outcome uncertain until reconciled.

## Example

A client loses the response to CreateOrder. A retry with the same key and payload returns the original order ID. A changed payload under that key yields the agreed conflict. Neither retry creates another order or dispatch obligation.

## Verification

Cancel before the first write and verify zero orders and messages. Race two retries against the actual provider in isolation, drop the acknowledgement, then inspect state from a fresh context. Check unauthorized access, logs for sensitive data, and recovery after worker restart where relevant. Run targeted tests, affected builds, broader tests and formatting checks.

## Output

Report the changed files, rule ownership, effects, command results, skipped checks and rollout or rollback risks.
