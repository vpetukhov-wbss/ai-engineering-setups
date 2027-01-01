---
name: delivery-infrastructure
description: "Plan .NET hosting, CI/CD, containers, migrations, rollout, monitoring and rollback."
---

# Design delivery and recovery

## Workflow

1. Inspect the current pipeline, deployment manifests, runtime, hosting policy, traffic, uptime and recovery objectives, data sensitivity and locality, budget and on-call capacity. Identify the bottleneck and trust boundaries before changing topology.
2. Sketch ingress, DNS, TLS termination, private services, storage, administration and CI identities. For containers use pinned multi-stage builds, minimal non-root runtimes, environment-specific configuration and secret references, resource limits, distinct liveness/readiness and graceful draining.
3. Build once. Run tests and scans, publish an immutable artifact, stage it, verify, obtain approval and promote the same artifact in waves. At each deployment boundary use `/production-readiness staging suggest` or `/production-readiness production suggest`. Keep the artifact identity across promotion.
4. For each wave define owner, cohort, control group, representative traffic floor, observation period, SLO thresholds, stop signal, reversal and smoke checks. Use OpenTelemetry correlation across HTTP, SQL and queues. Tie alerts to the runbook and an owner.

## Decisions

- Keep a working pipeline for a small predictable service. Compare Compose, managed hosting and Kubernetes by demonstrated scale, failure isolation, cost and team capacity. For a homelab, reuse existing tooling. Evaluate Ansible, Jenkins and Gitea where appropriate. Protect private endpoints with VPN or controlled access, including WireGuard or Cloudflare Tunnel with Access where selected. Revisit topology if measured peak load exceeds tested capacity or recovery misses objectives.
- Prefer rolling deployment for compatible versions. For higher risk choose a canary or blue-green cutover with a tested reversal. Neither strategy undoes committed data or external effects.
- Zero errors across zero requests is inconclusive. Hold for missing thresholds, insufficient traffic or missing telemetry. Use approved representative synthetic checks where valid. Stop expansion on a breached limit.

## Example

A worker writes a new format its predecessor cannot read. Deploy compatible readers first, keep legacy writes through the overlap, then gate new writes on reader coverage and a compatible fallback release. Backfill resumably. Test reverting against new records before retiring the legacy format.

## Verification

See `knowledge/DEVOPS_INFRA.md` and **Rollout gates** in `knowledge/VERIFICATION_PRACTICES.md`. Plan an expand/backfill/contract migration and a backup restore into an isolated target and compare actual recovery time and data loss to agreed objectives. Rehearse mixed versions, draining, rollback and a business smoke test. Label planned checks separately from observed results.

## Output

Return the smallest proposed diff, network trust diagram, compute/storage/network/support cost assumptions, promotion gates, migration sequence and recovery runbook. This is planning only. Do not execute cloud, CI, production, credential or migration changes.
