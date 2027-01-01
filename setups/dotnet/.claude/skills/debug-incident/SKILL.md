---
name: debug-incident
description: "Triage a .NET bug or incident, test causes and verify recovery and the fix."
---

# Diagnose a failure

## Workflow

1. Establish expected and observed behavior, onset in UTC, affected users and workflows, environment, release, recent changes and reproducibility. Record only sanitized identifiers. Identify ongoing loss, backlog or data exposure first.
2. **Active impact** — identify the incident owner, severity under local policy, decision log, communication cadence and next checkpoint. Define measurable recovery criteria. Prioritize reversible containment. Preserve evidence without delaying urgent mitigation.
3. **Isolated defect** — reduce to a failing input and regression test in a disposable environment. Follow control flow and state changes to the first divergence. Skip incident coordination when no service is affected.
4. For each plausible cause record a prediction, a result that would refute it and the safest distinguishing observation. Correlate logs, traces and metrics across HTTP, storage and workers. Compare affected and healthy cohorts. Use `knowledge/PERFORMANCE_OBSERVABILITY.md` for signal selection.

## Decisions

- Prefer a narrow flag change or traffic shift when supported. Before proposing rollback verify that earlier code can read current data and in-flight messages. Use `knowledge/DEVOPS_INFRA.md` for operational constraints. Do not execute production commands without explicit approval.
- A restart can restore service while the cause remains unknown. Preserve uncertainty when telemetry is missing. Identify what to measure on recurrence.
- If a fix is requested, change the smallest proven cause and rerun the regression and adjacent scenarios. Treat historical data reconciliation as a separate scoped operation with owner, preview and recovery plan. Avoid blind replay.

## Example

After rollback, HTTP 500s disappear but pending orders grow. Keep the fulfillment incident open. Check admission rate, completion rate, oldest pending age, retry volume and unique order outcomes. Determine whether the worker is stalled or capacity is simply below demand.

## Verification

Use **Recovery evidence** in `knowledge/VERIFICATION_PRACTICES.md` for delayed effects. Verify the affected journey under representative load for the agreed interval. Confirm backlog and latency return within objectives and reconcile missing or duplicate effects. Identify unresolved cohorts.

## Output

State impact and current recovery status first. Give the UTC timeline, mitigation and its observed effect, causal evidence and uncertainty, proposed or completed fix, regression results, data repair needs, monitoring, owners and next checkpoint.
