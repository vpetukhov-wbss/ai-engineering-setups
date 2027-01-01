# Release readiness report

Use one report per target. Start with **HOLD** until the required evidence is available. See the [review guide](../knowledge/PRODUCTION_READINESS.md) for scenarios, evidence and decision rules.

**Target and decision** — staging or production · suggest, check or implement · NO-GO, HOLD or GO · decisive reason

**Candidate** — service and affected clients · baseline → revision · immutable artifact ID per component · working tree differences · evidence time and source · reviewer

For each applicable row record **verified**, **blocked**, **unverified** or **not applicable**. Split mixed results. Cite the file and line, command and result, or run ID for this candidate. Explain exclusions. A blank required row is unverified.

| Control | Before staging | Additional proof before production | Status and evidence |
| --- | --- | --- | --- |
| Scope and CI | Acceptance criteria, review, pinned build, tests, scans and artifact | Same candidate passed staging smoke and critical journeys, change record and release notes | |
| R01 Health and metrics | Liveness, readiness and failure transitions | Probe behavior and alerts in the deployed topology | |
| R02 Observability | Trace a critical flow, latency and error budget | Dashboard, baseline, capacity and alert owner | |
| R03 Rate limits | Verify quotas, rejection and isolation | Check gateway and replica behavior at expected load | |
| R04 API compatibility | Contract diff and oldest supported client | Mixed-version and rollback compatibility | |
| R05 Logging | Safe structured fields and correlation | Sanitized search result linking a failure to a trace | |
| R06 Cache | Invalidation, authorization boundaries and stale reads | Multi-instance consistency and cold-start load | |
| R07 Event streams | Authorization, cancellation, reconnect and bounded queues | Proxy timeouts, resume behavior and connection budget | |
| R08 Flags | Both paths, safe defaults and owner | Actual rollout cohort, stop condition and reversal | |
| R09 Errors | Safe response contracts and exception mapping | Non-development behavior and support diagnostics | |
| R10 Resilience | Time budgets and safe retries under failure | Staging fault results and upstream capacity | |
| R11 Security and isolation | Least privilege, tenant and access tests, separate secrets and test data | Review production configuration differences and outstanding scan findings | |
| R12 Data and events | Migration rehearsal, compatibility and replay | Restore evidence, recovery objectives and rollback limits | |
| R13 Workers and shutdown | Drain and duplicate delivery tests | Rolling restart with in-flight work and bounded recovery | |
| R14 Operations | Smoke plan, rollback target and owner | Runbook, rollback rehearsal, observation window and on-call coverage | |
| Clients and stores | Relevant UI, device, signing and privacy checks | Release build evidence per affected target, store-specific approval | |
| Approval | Project's staging policy | Explicit human approval for this production candidate and window | |

## Findings and next action

| ID and severity | Observed failure or missing proof | Impact and evidence | Smallest fix and verification | Owner |
| --- | --- | --- | --- | --- |
| | | | | |

List executed checks separately from proposed checks. Name the first post-deploy smoke test, stop signal, decision owner and recovery action. On a code change, record which results must be refreshed. Keep credentials, personal data and raw production payloads out of the report.
