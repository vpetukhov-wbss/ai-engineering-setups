---
name: agent-architecture
description: "Choose and design a safe, bounded AWS or hybrid AI-agent architecture with an inspectable decision and acceptance gates."
---
# Agent architecture review
1. Read `knowledge/AWS_AGENTIC_AI.md` and the project architecture. Write the user goal and deterministic alternative.
2. Compare simple workflow, one agent, supervisor/worker and durable orchestration using cost, reliability, latency, tenant isolation and tool authority.
3. Map model provider, tools, memory/RAG, authorization, state persistence, retries, budgets, human approvals and tracing.
4. Compare AWS managed vs existing/self-hosted infrastructure; verify current region, account permissions, prices and service limits before selecting.
5. Draft `templates/AGENT_DESIGN_SPEC.md` with evaluable scenarios and rollout/rollback.
6. Implement only if asked; no cloud provisioning, IAM changes, paid services or production deployment without permission.
