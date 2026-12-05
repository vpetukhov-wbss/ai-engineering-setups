# AI Agent Design and Review

## Purpose
- Business outcome / stakeholders:
- Why deterministic code or simple retrieval alone is insufficient:
- Scope / non-goals:
- Existing stack and deployment:

## Topology
- Single agent / workflow / supervisor+workers:
- Model provider & fallback policy, required consent:
- State / checkpoint storage / resume:
- Tools (name, authority, schema, idempotency, timeout):
- RAG source, versioning, ACLs and retrieval evaluation:
- Tenant identity, scope propagation and isolation:
- Region, PII/security rules, IAM and egress:

## Budgets
- Maximum steps / tool calls / tokens / retries / duration:
- Per-tenant daily/monthly costs and noisy-neighbor policy:
- Latency SLO and capacity fallback:

## Failure paths
- Tool timeout/cancellation/retry:
- Crash between external side effect and database commit:
- Unsafe tool output / prompt injection:
- Loss of model/provider/region:
- Human review and rollback:

## Proof
- Golden workflows and malicious-negative cases:
- Cross-tenant and document ACL tests:
- Groundedness/citation validity:
- Cost and p95/p99 latency:
- Approval to provision paid infrastructure:
- Actual build/test evidence:
