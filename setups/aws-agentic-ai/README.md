# AWS Agentic AI Engineering Setup

Reusable, **opt-in** Claude Code engineering baseline for production-grade AI agents, RAG and multi-tenant agent platforms deployed on AWS. Derived from eight official AWS Prescriptive Guidance guides, with original practical synthesis. Review dates: 2026-12-04.

This is **not** a deployment, a prompt dump, a Bedrock subscription or a model-provider mandate. Keep local Qwen / self-hosted solutions unchanged unless the project explicitly chooses AWS.

## Install (preview first)
```bash
python3 scripts/install.py --preset aws-agentic-ai --target /path/to/agent-project
python3 scripts/install.py --preset aws-agentic-ai --target /path/to/agent-project --apply
```

The installer skips existing files by default. Existing Claude/Copilot instructions are not overwritten unless explicitly requested; review any conflicts and merge applicable rules manually.

## What is included
- `CLAUDE.md` — AWS agent architecture, authorization, tenant data, reliability and cost controls.
- `knowledge/AWS_AGENTIC_AI.md` — design patterns, choice guidance and eight translated/high-level summaries.
- `knowledge/SOURCES.md` — exact eight AWS documentation URLs, original LinkedIn index, limitations and verification rules.
- `.claude/rules/` — path-scoped agent/tool safety, RAG/context engineering and deployment constraints.
- `.claude/skills/` — `/agent-architecture`, `/rag-evaluation`, `/agent-security-review`.
- `templates/AGENT_DESIGN_SPEC.md` — an inspectable ADR-style checklist before new implementations.

## Engineering sequence
Problem/use case -> determine whether deterministic workflow is sufficient -> agent pattern -> tool permissions and isolation -> RAG source quality -> evaluation data -> bounded workflow -> observability and cost limits -> integration tests -> independent security review -> staged rollout.

## Known scope and exclusions
- AWS guidance is **architecture guidance**, not a requirement for AWS managed components in every project.
- Support .NET, TypeScript, Python or other languages already present; do not inject new language/runtime into a project without an explicit decision.
- Multi-agent orchestration is not mandatory; start with one bounded agent and human approval for important actions.
- Bedrock/AgentCore, Step Functions/Lambda, Aurora/OpenSearch/Neptune and other services are examples, chosen only after comparing cost/latency/region/compliance needs.
- Do not use production credentials, deploy, create paid cloud resources or persist private customer data in a public repo.

Start with [the playbook](knowledge/AWS_AGENTIC_AI.md) and [the source index](knowledge/SOURCES.md).
