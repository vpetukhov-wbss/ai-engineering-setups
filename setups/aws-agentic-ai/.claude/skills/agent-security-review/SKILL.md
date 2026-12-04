---
name: agent-security-review
description: "Review agent tool boundaries, prompt injection, multi-tenant access, credentials, data residency and cost budgets."
---
# Agent security review
1. Identify model/tool trust boundaries, identity and tenant propagation through API, agent, retrieval, provider and downstream tools.
2. Attempt prompt/tool injection, overprivileged tool calls, cross-tenant retrieval, unsafe argument resolution, SSRF and data exfiltration.
3. Inspect IAM, encrypted storage, secrets, audit logging, data deletion and egress/region policy.
4. Verify irreversible actions require independent approval, idempotency and authoritative source checks.
5. Exercise token/tool/step budget breaches, retry storms, lost checkpoints, stale data and unsafe fallback providers.
6. Report concrete file:line or architecture controls with severity, exploit scenario, minimal fix, tests and what remains unverified. Review only unless separately asked to implement.
