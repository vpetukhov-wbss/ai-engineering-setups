# Eight AWS agentic AI guides — applied engineering synthesis

Updated 2026-12-04. Original applied notes from AWS Prescriptive Guidance sources `AWS-01..AWS-08` in [SOURCES.md](SOURCES.md).

## 1. Foundations: when is an agent justified? (AWS-02)
An **agent** is goal-driven software that can choose steps, reason about tool responses and take authorized actions toward a delegated objective. A conventional workflow follows deterministic transitions. An LLM chatbot may answer questions without deciding or executing actions. Do not confuse these categories.

**Practical choice:** static lookup -> database query/RAG; known order steps -> deterministic workflow; adaptive tool-selection with unpredictable intermediate reasoning -> bounded agent. Always keep action authority on the server.

## 2. Agentic patterns and workflows (AWS-01)
Useful patterns:
- **Single-agent tool use:** one agent with few typed, least-privilege tools; best MVP starting point.
- **Plan -> execute -> verify:** create a bounded plan, run steps and verify against independent facts; keep explicit max steps and budgets.
- **Supervisor + specialists:** split roles only if separation improves quality/latency or permission boundaries, not because multiple agents seem advanced.
- **Event-driven/durable state machine:** decouple long operations, record checkpoints, retries, human approval and compensations.

**Review:** error loops, step budgets, untrusted tool output, partial success, compensations, repeated side effects, tenant budget and tracing.

## 3. Writing for RAG (AWS-03)
Content architecture often dominates vector-store micro-tuning. Give documents descriptive titles/headings, clear definitions, consistent names/acronyms, meaningful sections, source and update timestamps, ownership, access control labels and explicitly scoped facts. Avoid giant pages with mixed unrelated topics or outdated duplicated instructions. Use domain-specific chunking where each chunk is interpretable with its document metadata.

Measure retrieval: gold question -> expected relevant chunks -> retrieved chunks; compare precision/recall, re-rank, hallucination and citation validity. An embedding similarity score is **not** authorization or truth verification. For multilingual content, keep language/version metadata and test both Bulgarian and English queries.

## 4. Frameworks, protocols and tools (AWS-04)
Evaluate a framework by developer learning cost, debugging/observability, state persistence, typed tool constraints, API compatibility, cost and maintenance. MCP supplies a model-tool/context interoperability surface; A2A targets inter-agent communication. These protocols are not authorization engines. Tool endpoints must validate caller identity/tenant/roles, arguments, scopes, quotas and idempotency. Framework choice must not leak provider SDKs into domain logic.

## 5. Multi-tenant architectures (AWS-05)
Compare:
- **Pool:** tenants share compute/runtime, cheaper but require explicit tenant context, noisy-neighbor controls, token budgets, ACL-scoped retrieval and safe logging.
- **Silo:** dedicated runtime/resources improve isolation/control, at greater cost.
- **Bridge/hybrid:** share some components while isolating sensitive or high-value workloads.

Evaluate identity propagation from HTTP to agent to tool to database/vector search; each boundary enforces tenant scopes, not just prompt instructions. Track per-tenant p95, queue saturation, rate limits and data deletion/retention. Cloud resources alone do not guarantee isolation.

## 6. Healthcare RAG as a security reference (AWS-06)
The guide uses healthcare knowledge and patient-data scenarios to illustrate the importance of authoritative sources, specialized retrieval and data governance. Generalizable lessons apply to law, insurance, regulatory reporting and other sensitive domains: minimization, provenance, regional restrictions, human review and systematic evaluation. Do not treat generated outputs as medical decisions or casually place private records in broad shared indexes.

## 7. Choosing a vector store (AWS-07)
Choose from requirements **before** choosing AWS product:
- retrieval scale and embeddings dimensions, index latency, HNSW/other indexes
- hybrid/lexical queries, filters, tenant ACLs, updates, deletes, retention and index rebuild
- consistency, deployment model, maintenance and cost under actual traffic
- capability to retrieve the correct passage, not just approximate neighbors

Candidate AWS options can include OpenSearch or Aurora/PostgreSQL/pgvector depending on needs. Self-hosted PostgreSQL+pgvector may be excellent for small/mid-size applications. Benchmark using gold questions; avoid adding a separate vector database because a guide mentions one.

## 8. Serverless agentic architectures (AWS-08)
Bedrock offers managed foundation models; AgentCore offers managed agent capabilities; Lambda provides event-driven compute, Step Functions durable orchestration. Use them based on actual workload shape and regions. Lambda has finite invocation duration (check current limit); long reasoning must be checkpointed and resumed via durable steps/queues, not hidden inside an endless function. Control retries, state transitions and cost explosion. A serverless bill can grow rapidly with tool loops/embedding calls even without idle servers.

## Proposed architecture options

```text
User/API -> Auth + Tenant Context -> Budget/Rate Gate -> Agent Orchestrator
                        |                     |
                        |                Tool Registry (typed, scoped)
                        |                     |
                        |         Human approval for write effects
                        |                     |
                   RAG Retriever ---> authorized curated knowledge
                        |
                    AI Provider adapter (local Qwen / Bedrock / other)
                        |
              Telemetry + state checkpoints + usage/cost audit
```

**Option A, self-hosted:** .NET/Node control plane, local Qwen, PostgreSQL+pgvector and Redis when justified.
**Option B, AWS managed:** API Gateway/IAM or Cognito, Bedrock, Step Functions/Lambda, AWS storage/vector option.
**Option C, hybrid:** public/tenant control plane in existing infrastructure, optional AWS fallback through policy and explicit consent. Do **not** silently change a project's no-cloud/no-paid-provider contract.

## Production acceptance gates
- Problem justifies an agent; deterministic baseline was evaluated.
- One written tool contract with strict JSON schema, role/tenant authorization and no model-held secrets.
- Human confirmation + idempotency for meaningful irreversible actions.
- Offline gold dataset and negative tests for tool prompt-injection, hallucinations, unsafe retrieval, tenant mixing, expired documents and budget overruns.
- Failure/retry/timeout/step limits and durable checkpoint design, including mid-operation process crash.
- p50/p95, token spend, per-tenant cost, tool-success, groundedness, retrieved-citation validity and unsafe-action metrics measured.
- IAM and regional data policy reviewed, infrastructure spend approved; rollback plan documented.

## WBSS project applicability (examples, not work authorized)
- **qwen-hosting:** borrow multi-tenant safeguards, tool safety, RAG writing guidance and evals; keep its local Qwen/no paid provider MVP decision.
- **cakeshopcommerce:** tool-assisted FAQ and configuration with authoritative pricing/stock and customer confirmation.
- **FoodReg/regulatory systems:** dated citations, verifiable knowledge versions, high-quality ingestion and human review.
- **HomeLab:** evaluate cloud/hybrid options separately; do not attach AWS infrastructure to existing HomeLab without owner approval.

This setup changes **engineering knowledge and planning**, not deployed infrastructure.
