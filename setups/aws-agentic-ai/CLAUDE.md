# AWS Agentic AI Engineering — Claude Code project contract

## Mission
Build safe, measurable and maintainable AI agent systems using AWS services **only when AWS is the intended platform**. Technology selection must follow project constraints, not product marketing. Preserve existing .NET/Angular/Node/MAUI/other project conventions and deployment decisions.

## Start here
1. Inspect actual repository, current AWS account/region boundaries, existing model hosting, connected tools, data classification and dependencies. Do not assume there is a paid AWS account or permission to create resources.
2. Identify one workflow with measurable outcomes and whether a deterministic process or RAG search would suffice before introducing agent autonomy.
3. Choose bounded single-agent, workflow, supervised multi-agent, or event-driven design with explicit reasons. Sketch success, failure and cancellation/recovery paths.
4. Choose durable orchestration only for tasks requiring resume/retry; account for Lambda timeouts and Step Functions cost/state limits.
5. Establish identity, tenant isolation, tool allowlist, server-side schema validation, human confirmation for irreversible actions, idempotency, cost/latency budgets and redaction before implementation.
6. Prefer portable model/tool contracts. Amazon Bedrock/AgentCore/Lambda/Step Functions/OpenSearch/Neptune are conditional adapters, not required dependencies.

## RAG/context engineering
- Version and curate documents: owners, metadata, freshness, source ACLs, citations, ingestion provenance and deletion.
- Clean structure and domain terminology **before** chunking/embedding. Benchmark chunk size, overlap, hybrid retrieval, filters and reranking; never assume vector similarity is enough.
- Every retrieval must enforce tenant and document authorization at query time; an LLM prompt cannot enforce access.
- Do not invent citations or substitute RAG memory for authoritative transactional systems.
- Measure retrieval hit rate, groundedness, citation correctness, freshness, cost and harm/false-positive cases with test datasets.

## Agent execution
- LLM output is untrusted. Validate tool identifiers, JSON schema, arguments, resources and scopes on the server.
- Keep payment, order, stock, price, user permissions and other authoritative state outside model control.
- Set budgets for tokens, wall time, model calls, retry count, agent steps, tool invocations and cumulative cost per tenant/application.
- Bound tool concurrency, retries and distributed work; persist progress when workloads may outlive request/Lambda duration.
- Prefer deterministic state machines and durable execution for irreversible multi-step workflows.
- No silent autonomous cloud-admin/IAM/secret/financial actions; require explicit review and approval.

## Security / operations
- Apply least-privilege AWS IAM, tenant-scoped credentials, network boundary, encryption, key rotation, regional residency and prompt/tool-injection defenses.
- Do not log raw prompts, personal documents, API tokens, tool credentials or customer secrets; use bounded safe telemetry.
- Monitor cost, throttle/cache/rate limits, tool failure, stale context, tenant noisy-neighbor impact, p50/p95 latency, completion and unsafe action rates.
- CI verifies schemas, policy tests, tool authorization, privacy, cross-tenant negatives and workflow evals. Report actual executed checks.

## Context and verified delivery
- Use scoped rules and relevant skills, and read long docs by heading, identifier and section. Include related invariants, owner decisions and contracts; expand when evidence requires it. Verify claims against current code/tests.
- Keep project facts and memory indexes concise; preserve detailed knowledge in linked topics. Start a fresh session for unrelated work after saving essential handoff context.
- Use Sonnet for routine tasks and escalate model, effort or independent review when complexity or risk warrants. Reproduce failures before fixing and run relevant approved checks after the final change. Use `/efficient-task`, `/failure-root-cause` and `/evidence-review` when installed; never treat a local receipt as a CI pass.

## Useful skills and references
- `/agent-architecture`: choose architecture/pattern with ADR and costs.
- `/rag-evaluation`: evaluate source writing, retrieval, embeddings and groundedness.
- `/agent-security-review`: isolate multi-tenant agents and govern tools.
- `knowledge/AWS_AGENTIC_AI.md`, `knowledge/SOURCES.md`, `templates/AGENT_DESIGN_SPEC.md`.

**Never deploy AWS infrastructure, change IAM or incur cloud costs without explicit user authorization.**
