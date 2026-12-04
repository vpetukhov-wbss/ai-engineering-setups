---
paths:
  - "**/*.cs"
  - "**/*.ts"
  - "**/*.py"
  - "**/*.tf"
  - "**/*.yaml"
  - "**/*.yml"
---
# AWS agentic architecture guardrails
- Read `knowledge/AWS_AGENTIC_AI.md` and `knowledge/SOURCES.md`; project architecture and approved ADRs override this optional setup.
- Prefer deterministic workflow or simple RAG to an autonomous agent unless adaptive tool decisions provide measurable benefit.
- Make agent loops finite (steps, tokens, deadline, retries, tool count, cost); handle cancellation, errors, compensation and durable resume.
- Use typed server-authorized tools and immutable approval records for irreversible business operations. An LLM cannot authorize its own access.
- Keep provider APIs and AWS SDKs in Infrastructure/adapters. AWS Bedrock, AgentCore, Lambda and Step Functions are selectable, not required.
- Determine data residency, tenant context, least-privilege IAM, secret redaction, tool egress, provider and budget limits first.
- Document expected p50/p95, cost per workflow, error and groundedness metrics, backpressure, testing and rollback before launch.
- Never provision AWS resources, enable paid services or deploy without explicit approval.
