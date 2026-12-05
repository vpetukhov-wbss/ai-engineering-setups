# Official AWS Agentic AI reading ledger (2026-12-04)

Original LinkedIn index by Ashley Nicholson (2026-12-01): https://lnkd.in/p/dFW78meU — **a roundup, not the source**. This setup draws from eight AWS-owned Prescriptive Guidance pages. Links checked as of 2026-12-04; most introduction pages were read directly, while the healthcare introduction was cross-checked through search due to intermittent page availability. Read linked subpages at implementation time.

1. AWS-01 — [Agentic AI patterns and workflows on AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/introduction.html): reusable single-agent/workflow/multi-agent patterns and event-based coordination.
2. AWS-02 — [Foundations of agentic AI on AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-foundations/introduction.html): autonomy vs deterministic automation, perception/decision/action/coordination.
3. AWS-03 — [Writing best practices to optimize RAG applications](https://docs.aws.amazon.com/prescriptive-guidance/latest/writing-best-practices-rag/introduction.html): documentation structure, chunk clarity, consistent terminology and context engineering.
4. AWS-04 — [Agentic AI frameworks, platforms, protocols, and tools on AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-frameworks/introduction.html): framework selection, MCP, A2A and tool boundary decisions.
5. AWS-05 — [Building multi-tenant architectures for agentic AI on AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-multitenant/introduction.html): pooled vs siloed deployment, noisy-neighbor control, authorization, tenant economics.
6. AWS-06 — [Creating RAG solutions on AWS for healthcare](https://docs.aws.amazon.com/prescriptive-guidance/latest/rag-healthcare-use-cases/introduction.html): regulated data, domain knowledge, augmented retrieval; healthcare examples are for architecture learning, not clinical advice.
7. AWS-07 — [Choosing an AWS vector database for RAG use cases](https://docs.aws.amazon.com/prescriptive-guidance/latest/choosing-an-aws-vector-database-for-rag-use-cases/introduction.html): vector-store tradeoff analysis, query/filter/cost requirements.
8. AWS-08 — [Building serverless architectures for agentic AI on AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-serverless/introduction.html): AWS Bedrock/AgentCore, Lambda/Step Functions, event-driven cost and operations.

## Attribution and usage
These are **independent, condensed engineering interpretations**, not copies of AWS diagrams, examples or copyrighted pages. Confirm AWS service limits, pricing, region availability, cloud security guidance and protocol versions before implementation; they change rapidly. Architecture patterns can be adapted to a self-hosted stack without pulling in AWS.
