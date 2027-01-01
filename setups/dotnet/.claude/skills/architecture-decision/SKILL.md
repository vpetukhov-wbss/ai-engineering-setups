---
name: architecture-decision
description: "Compare .NET Clean Architecture, Vertical Slices, DDD, CQRS, modular monoliths, services or The Standard. Draft an ADR."
---

# Decide one architectural question at a time

## Workflow

1. Read the relevant ADRs, project references, deployment units, data access, tests and operational evidence. State the constraint, owner and consequence of keeping the current approach.
2. Walk a feature from entry point to persistence, through a failure and through the next expected change. Locate costly coupling or an invariant that lacks protection.
3. Compare the status quo, smallest viable change and a credible alternative on the same criteria. Include consistency, reliability, delivery and operating cost, security, testing, onboarding, migration and reversal. Use the decision matrix in `knowledge/ARCHITECTURE_PLAYBOOK.md`.

## Decisions

| Question | Evidence and choice |
| --- | --- |
| Who deploys and owns the data? | Keep joint deployment where practical. Consider services for demonstrated autonomy, isolation or scaling needs. Price latency, versioned events, retries, deduplication, tracing and independent operations. |
| Where must state agree? | Name the module and transaction owner. Specify public contracts, acceptable staleness and recovery across boundaries. |
| How is code organized? | A modular monolith can use Vertical Slices within modules and Clean Architecture dependency rules around domain logic. For The Standard follow the established Exposer, Service and Broker flow without adding parallel layers. |
| Do reads and writes diverge? | Logical CQRS can use one store. Justify a separate projection, mediator or broker independently. |

## Example

One team deploys Orders and Inventory together. The PlaceOrder slice calls the Inventory reservation contract. Inventory owns stock. An unavailable item must leave no confirmed order. See **Module boundaries** in `knowledge/APPLICATION_DECISIONS.md` for alternative consistency choices.

## Verification

For the example, verify that an architecture check rejects Orders references to Inventory internals. Test a failed reservation and trace both persisted outcomes. For other decisions name the forbidden dependency or failed behavior and how to detect it. Define an observable revisit trigger, such as repeated joint releases missing a documented delivery target.

## Output

Use `templates/ADR.md` with evidence, costs, decision status, migration and rollback. For analysis return a proposed ADR inline. Write an ADR when requested. A recommendation alone authorizes no migration.
