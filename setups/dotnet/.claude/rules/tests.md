---
paths:
  - "**/tests/**"
  - "**/Tests/**"
  - "**/*.Tests/**"
  - "**/*.UnitTests/**"
  - "**/*.IntegrationTests/**"
  - "**/*.ContractTests/**"
  - "**/*.FunctionalTests/**"
  - "**/*.Specs/**"
  - "**/*Tests.cs"
  - "**/*.Test.cs"
  - "**/*_Test.cs"
  - "**/*Spec.cs"
  - "**/*Specs.cs"
---

# Test behavior and failure modes

- For suite design or a risky change use `.claude/skills/test-strategy/SKILL.md`. Tie each business rule to a fixture, action, result and forbidden effects. Include boundaries, authorization, other tenants and relevant cancellation or replay cases.
- Use deterministic unit tests for pure rules. For relational translation, constraints and competing writers use the production database engine in disposable isolation. Mocked LINQ cannot prove provider behavior. Never use live production resources.
- Isolate data and external effects per test. Avoid shared mutable process settings in parallel suites. Use barriers, controlled clocks and bounded waits instead of sleep-based assertions.
- Verify discovery and execution of the intended tests. Report commands, passed, failed, skipped and unverified cases. A zero exit code with no matching tests leaves the risk open.
