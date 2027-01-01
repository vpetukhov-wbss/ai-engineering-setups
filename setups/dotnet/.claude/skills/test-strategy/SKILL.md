---
name: test-strategy
description: "Design risk-based .NET tests for domain rules, EF, APIs, workers, Blazor and MAUI with pass criteria."
---

# Turn risks into tests

## Workflow

1. Extract acceptance rules and irreversible effects. Prioritize by user impact, likelihood and difficulty of recovery. Identify which failure would invalidate each rule.
2. For each material risk write a row with rule, priority, layer, initial state, action, observable result, negative control, isolation, command and pass criterion. Include null or invalid inputs, boundaries, permissions, cross-tenant access, cancellation, duplicate delivery, retries and migration recovery where relevant.
3. Inspect the repository's SDK, test runner, project names, CI filters and supported environments. Derive commands from those facts. Deliver a plan by default. Write tests only when requested.

## Decisions

Choose the cheapest layer that can expose the failure. Add another layer only for a separate risk. See `knowledge/TESTING_QA.md` for fixtures and suite placement.

- **Pure rules** — unit tests with boundary pairs. If rounding is specified as decimal ties-to-even at two places, expect 1.005 → 1.00 and 1.015 → 1.02.
- **Persistence** — isolated instance of the production database engine, via Testcontainers when supported, for constraints, query translation, migration and transaction behavior. Mocking LINQ misses these.
- **Contracts and access** — HTTP host with real routing, policies and serialization. For events check consumer compatibility, replay and restart.
- **Clients** — Blazor component or MAUI view model for state. Use devices for lifecycle and native permissions. Reserve E2E for critical journeys. Add load, restore or architecture tests against explicit targets.

## Example

Cancellation and production start both require a pending order. Use two independent contexts, distinct commands and a bounded synchronization point. Exactly one transition succeeds. From a fresh context verify final state matches the winner, only its required effect exists and the loser reports the agreed conflict. See **Competing transitions** in `knowledge/VERIFICATION_PRACTICES.md`.

## Verification

Use unique fixtures, controlled clocks, bounded waits and cleanup. Avoid production resources and sleep-based races. Name a minimal defect that should fail the test and reproduce before fixing when feasible. For permitted runs verify target, discovery, execution and assertion results. Exit 0 with zero matching tests leaves the risk unverified. Check the project, framework, adapter and filter.

## Output

Give the prioritized matrix and commands. Separate proposed from executed checks. Report discovered, passed, failed and skipped counts when available, missing infrastructure, uncovered risks and the next decisive test.
