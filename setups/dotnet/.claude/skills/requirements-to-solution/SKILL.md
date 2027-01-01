---
name: requirements-to-solution
description: "Turn a business request into domain rules, acceptance examples, scoped design choices and a testable delivery plan."
---

# Translate requirements into a solution

## Workflow

1. Read the request, nearby behavior, tests, contracts and ADRs. Preserve the business vocabulary. Distinguish reported needs from verified facts. Without repository access identify assumptions and how to validate them.
2. Use the relevant sections of `templates/BUSINESS_BRIEF.md`. Identify outcome, actors, tenant and resource permissions, exclusions, data owner and system of record.
3. For conditional rules build a decision table. For a lifecycle list allowed transitions, guards, resulting events and prohibited effects. Tie each requirement to an owner, input, Given/When/Then test and observable result.
4. Identify material constraints on latency, peak load, availability, audit, privacy, offline use, budget and team capacity. Give a measurement method. Mark missing targets as unknown.
5. Ask only questions that change a safe decision. Record other assumptions with confidence, owner and validation plan.

## Decisions

- A translation typo needs the exact locale, value and a rendering check.
- For a consequential boundary change, compare viable options using `knowledge/ARCHITECTURE_PLAYBOOK.md` and take the decision to `/architecture-decision`. Evaluate failure recovery, change cost, scale and team fit.
- Separate permission to decline individual lines from permission to substitute products. Leave substitution pending clarification of consent if the policy is missing.

## Example

“Cancel until production starts.” Given an authorized buyer and production operator acting on the same accepted order version, when cancellation races production start, at most one transition may succeed. A cancelled order cannot start production. Confirm whether either action has priority. See **Competing transitions** in `knowledge/APPLICATION_DECISIONS.md`.

## Verification

Walk success, invalid input, unauthorized access, simultaneous actions and integration failure where relevant. Check that the tests cover both the new state and absence of forbidden effects. Identify the transaction owner, API response, retry rules and telemetry for each risky step.

## Output

Return the relevant parts of `templates/SOLUTION_PROPOSAL.md` with dependencies, acceptance tests, phased rollout and rollback. Estimate ranges only on request. Keep analysis separate from implementation unless both were requested.
