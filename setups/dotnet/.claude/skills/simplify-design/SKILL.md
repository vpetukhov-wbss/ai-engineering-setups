---
name: simplify-design
description: "Simplify a .NET design using characterization tests, KISS, DRY and YAGNI while preserving contracts, policies and effects."
---

# Simplify a design without changing behavior

## Workflow

1. Name the maintenance problem and baseline. Count rules edited for one policy change, hops needed to trace a request, or allocations under a representative workload.
2. Trace callers, DI registrations, configuration, public contracts, authorization, database writes and external effects. Identify the owner and reason to change each repeated block.
3. Characterize observable behavior before refactoring. Control time, inputs and external dependencies. Record return values or errors, persisted state, and the number and order of calls. Flag surprising existing behavior separately.
4. Change one seam at a time. Reuse the repository's conventions in `knowledge/DOTNET_CSHARP.md` where applicable. Keep meaningful types and dependencies explicit.

## Decisions

- If three handlers enforce the same status rule owned and revised together, move the policy to that domain owner and test each entry point. Keep the public contracts stable.
- If similar formulas vary by policy, owner or rounding, retain independent names and tests. Avoid a shared function with switches for unrelated business rules.
- Inline a pass-through wrapper, single-use factory or redundant mapping only after ruling out lifetime, substitution, audit, serialization and boundary responsibilities. Prefer local composition over a broad base class, generic repository or shared utilities package.

## Example

A legacy flow saves an eligible order then notifies an adapter. Replace nested conditions with guard clauses. The ineligible path still produces zero effects, the accepted path saves before sending and a failed save never sends. See **Characterization before extraction** in `knowledge/APPLICATION_DECISIONS.md`.

## Verification

Run the same cases before and after each step, including boundary values, integration failures and denied callers. Compare API and persistence contracts. Use `knowledge/TESTING_QA.md` for test scope. If intent and observed behavior differ, isolate the proposed bug fix from the refactor.

## Output

Show the original and resulting change sites, retained boundaries, measured improvements, commands and gaps. Recommend leaving code in place when the proposed abstraction adds more decisions than it removes.
