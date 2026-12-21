# Can this .NET release go to staging or production?

Start with one user journey that the release could break. Identify the service, dependent jobs, consumers, data and recovery path. For example, an order can be accepted twice even when the API returns 200 and every container is healthy. A useful release review explains how the team would detect that failure and what would stop a second charge.

This guide turns [Kanaiya Katarmal's ten .NET topics](https://lnkd.in/p/dA8HasGt) into checks R01–R10. The two deployment decisions, failure exercises, R11–R14 and examples are additions for this setup. Reviewed 2026-12-21. Use the project's pinned runtime, libraries, hosting contracts and release policy.

## Choose a question

| In Claude Code | What you get |
| --- | --- |
| `/production-readiness staging suggest Orders API and worker` | Read-only risk review, evidence gaps and proposed tests. This is the default when preparing a deployment. |
| `/production-readiness staging check Orders API and worker` | The same review plus safe local checks that the project allows, with actual outcomes. |
| `/production-readiness staging implement R10-1` | A local change and regression test for that specific finding from the current report. |
| `/production-readiness production check Orders release 42` | Comparison with staging, remaining production risks, approval and recovery evidence. |

The main session coordinates. The optional `devops-sre` reviewer can inspect permitted files and challenge evidence. It has no shell or edit tools. None of these commands deploys, calls a live endpoint, changes a flag, runs a migration against a shared database or approves a release. The workflow relies on project permissions and CI controls. It does not intercept external deploy commands.

## Decide at the right boundary

| Evidence | Before deploying to staging | Before promoting to production |
| --- | --- | --- |
| Candidate | Identify baseline, release revision, CI run, immutable build ID or digest for each component. Verify required reviews, build, acceptance tests and scans. | Compare the candidate with the CI artifact and the version that actually ran in staging. Rebuilding the same commit requires new evidence for the new artifact. |
| Environment | Verify isolated data, test accounts, provider sandboxes and separate secret references. Confirm no live charges, email or shared queue consumers. | Explain differences in configuration, flags, identities, network policy, replica count, resource limits and external endpoints. Compare references and redacted metadata only. |
| Behavior | Verify local or CI tests for affected risks. Define the staging smoke steps, expected results, owner and fail conditions in advance. | Require actual staging run IDs and outcomes for startup, critical journeys, denial paths and relevant failures on that candidate. A planned test is still unverified. |
| Recovery | Identify the last working artifact, configuration, migration compatibility and a recovery procedure. Check planned recovery against the change. | Verify rehearsal results for the risky steps, data recovery limits, owner, alert route, release window, stop threshold and explicit human approval for this candidate. |
| After rollout | The operator records the running digest, checks readiness, runs the test journey and captures sanitized observations. | The operator observes the agreed signals for a representative interval and volume. Stop expansion on a breach, follow the recovery plan and verify the journey again. |

Use the [report template](../templates/RELEASE_CHECKLIST.md). Record the real run, candidate, timestamp and outcome for each required check. If a local file differs from the built revision, state which version the finding applies to. A passing build cannot establish a live setting, a successful restore or a production approval.

1. **NO-GO** if a required check failed or a confirmed blocker exists. Examples include a digest mismatch, unsafe cross-tenant access, a duplicate charge or an irreversible migration with no viable recovery.
2. **HOLD** if required evidence is absent, stale, inconclusive or for an unknown candidate. A skipped check, missing approval or dashboard with no representative traffic belongs here. List how to close each gap.
3. **GO** only for the named target when all required controls are verified and no blocker remains. Include residual risks. The decision is advisory and never grants deployment permission.

Use **verified**, **blocked**, **unverified** and **not applicable** per control. Give a reason for each exclusion. Separate required controls from recommendations using project policy, the affected path and consequences. Missing information is not an exclusion. A worker with no streaming clients can exclude R07. A gateway can enforce R03 if there is evidence that all relevant traffic passes through it. Preserve stricter project gates.

## Ten runtime checks

For each applicable row, follow the behavior from registration through the actual endpoint, consumer or middleware to a test and an observation. Use isolated fixtures for failure exercises. For a live environment, request existing sanitized evidence or propose an operator-run check.

| ID and question | Evidence or failure exercise | Smallest useful response |
| --- | --- | --- |
| **R01 · Health and metrics** — Should this instance receive traffic? | Check probe paths, ports, timeouts and tags in the host and deployment manifest. Delay the required database, then restore it. Readiness should reflect service ability, the process should stay live and recovery should be visible in metrics. | Separate process liveness from bounded dependency readiness checks. Keep optional dependencies from ejecting every replica. Restrict diagnostic detail. |
| **R02 · Observability** — Can the owner locate a slow order? | Follow a synthetic request from API through database, queue and worker to an external call. Correlate duration, error rate and backlog with one trace. Check sampling and alert delivery. | Restore the missing trace context or instrument the slow boundary first. Use bounded metric labels and compare p95, errors and saturation against the agreed baseline. |
| **R03 · Rate limiting** — Can one client exhaust capacity? | Send a controlled burst for test tenant A while B makes an ordinary request. Check the configured rejection, e.g. 429, retry guidance where supported, bounded queues and the effective quota across replicas. | Partition by a trusted identity or bounded fallback. Review proxy trust, bypass paths and per-instance versus shared enforcement. Protect expensive work before it begins. |
| **R04 · API versioning** — Does the oldest supported client still work? | Compare the contract with the released baseline. Test an old client and mixed versions against renamed fields, enum additions, nullability, status codes and error shapes. Check event consumers too. | Prefer an additive change. When semantics must break, use the existing version policy, migration period, usage signal and retirement owner. |
| **R05 · Logging** — Can support diagnose a failure safely? | Induce one validation failure and one dependency error. Find them by trace ID and stable event fields. Review redacted samples for duplicate exceptions, tokens, cookies, payment data and raw request bodies. | Use structured templates, suitable levels and one exception logging boundary. Limit access and retention. Keep personal identifiers out of metric labels. |
| **R06 · Caching** — Which stale values are acceptable? | Identify a measured bottleneck, freshness budget, key dimensions and invalidation owner. Read the same resource ID under two tenants or roles. Change a permission or price, then simulate eviction and a cold burst. | Bypass sensitive output, correct partitioning or invalidate on change. Bound size and lifetime. Fix a poor query first when it explains the latency. Keep authoritative payment state durable. |
| **R07 · Server-sent events (SSE)** — Does a client need one-way updates? | If used, check content type, access and tenant filtering, gateway buffering, idle timeouts and slow readers. Disconnect and reconnect with the last event ID. Verify replay or a documented resync and cleanup on cancellation. | Bound per-client buffers, cap connections and document gap handling. Use existing polling or bidirectional transport when it meets the need. |
| **R08 · Feature management** — Can this rollout be stopped? | Test enabled, disabled and provider-unavailable paths. Check the target cohort, actual environment default, old/new data compatibility, owner and removal date. | Choose a safe default and a tested disable path. Enforce authorization independently of flags. A switch cannot undo completed writes. |
| **R09 · Exception handling** — What does a caller learn? | In a non-development test host, trigger validation, unauthenticated, forbidden, conflict, dependency timeout and unexpected error cases. Check status and stable client contract, trace ID and absence of stack traces or SQL. | Centralize mapping with the existing error contract, such as Problem Details. Distinguish cancellation from failure and preserve safe server-side diagnostics. |
| **R10 · Resilience and Polly** — Can the operation be repeated safely? | Inspect gateway, SDK and HTTP policies together. Test slow responses, 429 with Retry-After, transient 5xx, permanent 4xx and a timeout after a write was accepted. Count upstream attempts and committed effects. | Bound per-attempt and total time, propagate cancellation, and retry only eligible operations with backoff and jitter. Respect the remaining budget. Use a circuit breaker where justified. For uncertain writes reconcile by durable ID before replay. |

Use the implementation already supported by the project. Rate limits may live at ingress. An existing HTTP resilience handler may already use Polly. Check method eligibility before adding retries to an HTTP client. Adding a second policy can multiply downstream calls. Evaluate caching, SSE and flags only where the product needs them.

## Additional release risks

- **R11 · Security and tenant isolation.** Compare required scopes and roles with endpoint and worker enforcement. Test an authenticated user from another tenant against reads, writes and background effects. Check dependency, image and secret-scan outcomes, least-privilege runtime identity, trusted ingress, TLS and separation of staging from production. Never copy secrets or customer data into a report.
- **R12 · Data, events and recovery.** Review the actual migration or SQL, lock duration, backfill, disk budget and compatibility with the last working binary. Rehearse expansion, coexistence and eventual removal on representative disposable data. Verify recovery time and tolerated data loss against restore evidence. Check old messages, re-delivery, replay authorization and poison-message handling. A backup filename alone proves little.
- **R13 · Shutdown and workers.** During an isolated rolling restart, stop intake and drain or cancel within the host's termination window. Kill one replica after a side effect but before acknowledgement. With two consumers, verify resumption, no double effect and bounded retry or dead-letter behavior. Include scheduled jobs, leases and stale owners where applicable.
- **R14 · Rollout and ownership.** Specify the previous known-good artifact and config, who can stop the rollout, what signal triggers action and how long to observe it. Rehearse reversal, including compatibility with writes made by the new version. If rollback is unsafe, describe a tested forward repair and containment. Include the relevant UI or physical-device checks for client releases.

## Worked example — order submission

Illustrative evidence for an API and a worker, with fictitious identifiers. The checkout writes an order, dispatches a provider request and receives the result asynchronously.

| Observation | Finding and decision | Next action |
| --- | --- | --- |
| CI run 481 builds image A. A fake provider accepts the payment, drops the response and receives two operations on retry. | **R10-1 · NO-GO for staging.** The retry changes the operation key. Both attempts can take effect. | Keep one durable operation ID, reconcile uncertain outcomes and test that two deliveries cause one effect. Use `/production-readiness staging implement R10-1` for this fix alone. |
| The local regression passes after the fix. CI still describes A. | **HOLD for staging.** The edited version lacks a release build. | Build image B through normal CI. Repeat the affected checks. |
| CI run 482 verifies B. Isolation, rollback and all staging prerequisites are verified. No stream exists. | **GO for staging** only. **R07** is excluded because clients use polling. | The operator deploys separately and records a synthetic order, denied cross-tenant read, retry, trace and recovery result. |
| Staging run 97 passed on B. The proposed production image C was rebuilt from the same commit. | **NO-GO for production.** The digest differs. | Select the tested B or send C through CI and staging. With B and no production approval the decision is **HOLD**. |

Example recovery instruction for the release owner. On a confirmed duplicate provider effect, stop expanding traffic and pause dispatch through the existing runbook. Preserve the operation ledger, reconcile unsettled orders and resume only after verification. Reverting an image cannot reverse an external charge.

## Optional offline comparison for build pipelines

For an artifact identified by a Git revision and SHA-256 digest, compare the proposed release manifest against independently obtained CI and staging records. Example data below is synthetic. Use the actual build record for `ci` and the observed deployed artifact with its smoke outcome for `staging`. Run once per artifact. Never fill missing proof with the candidate values.

```json
{
  "ci": {
    "run": "build-482",
    "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "result": "passed"
  },
  "staging": {
    "run": "smoke-97",
    "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "smoke": "passed"
  }
}
```

For a project preset, place this example in a temporary `evidence.json` outside the checkout and pass its path. The following Bash example assumes the path is in `EVIDENCE`. For a personal installation, use the same path under `$CLAUDE_CONFIG_DIR` or `$HOME/.claude` in place of the project's `.claude`. Use `py -3` on Windows.

```bash
python3 .claude/skills/production-readiness/check_candidate.py production \
  --revision aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa \
  --digest sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb \
  --evidence "$EVIDENCE"
```

- Target `staging` compares the CI record only. Target `production` also compares the staging record. Revisions must be full lowercase Git IDs (40 or 64 hex digits), digests use `sha256:` plus 64 lowercase hex digits. Each result accepts `passed` or `failed`.
- Exit **0** means **MATCH** for the supplied fields. Exit **1** means **NO-GO** for a mismatch or failed result. Exit **2** means **HOLD** for incomplete, malformed or unverified inputs. Changing one hex digit in the staging digest should fail production while leaving the pre-staging comparison unchanged.
- The script reads a local file and prints field names and findings. It cannot authenticate records, query CI, verify approval or determine whether the test suite was sufficient. Check provenance against trusted pipeline runs. Keep deployment protections and manual approval independent. Projects using other immutable identifiers can compare them directly without this helper.

## Sources and version checks

The links below support the technical mechanisms. The decision criteria are recommendations for this workflow. Confirm APIs against the project's pinned version.

- **R01–R03** · [ASP.NET Core health probes](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/health-checks?view=aspnetcore-10.0), [.NET OpenTelemetry](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/observability-with-otel), [rate limiting](https://learn.microsoft.com/en-us/aspnet/core/performance/rate-limit?view=aspnetcore-10.0).
- **R04–R06** · [API compatibility and versioning](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-design), [logging](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/overview), [output cache policies](https://learn.microsoft.com/en-us/aspnet/core/performance/caching/output?view=aspnetcore-10.0).
- **R07–R10** · [SSE in ASP.NET Core 10](https://learn.microsoft.com/en-us/aspnet/core/release-notes/aspnetcore-10.0?view=aspnetcore-10.0#support-for-server-sent-events-sse), [browser event streams](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events), [feature management](https://learn.microsoft.com/en-us/azure/azure-app-configuration/feature-management-dotnet-reference), [error handling](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/error-handling?view=aspnetcore-10.0), [HTTP resilience and retry eligibility](https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience).
- **R11–R14** · [ASP.NET Core security](https://learn.microsoft.com/en-us/aspnet/core/security/?view=aspnetcore-10.0), [EF Core migration deployment](https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/applying), [hosted services and shutdown](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/host/hosted-services?view=aspnetcore-10.0), [safe deployment practices](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments).
