---
paths:
  - "**/Dockerfile"
  - "**/Dockerfile.*"
  - "**/*.Dockerfile"
  - "**/compose*.yml"
  - "**/compose*.yaml"
  - "**/docker-compose*.yml"
  - "**/docker-compose*.yaml"
  - "**/.github/workflows/**"
  - "**/azure-pipelines*.yml"
  - "**/azure-pipelines*.yaml"
  - "**/deploy/**"
  - "**/*.tf"
  - "**/*.bicep"
  - "**/Jenkinsfile"
  - "**/Jenkinsfile.*"
---

# Infrastructure and delivery

- For pipeline or topology changes use `.claude/skills/delivery-infrastructure/SKILL.md`. Inspect the current trust boundaries, capacity, recovery objectives and cost before recommending more infrastructure.
- Pin tools and images, minimize identity privileges and isolate untrusted builds from secrets. Use multi-stage images, non-root runtime where feasible, resource limits, health probes and graceful shutdown. Keep admin, SSH and database endpoints private behind appropriate access controls.
- Test and scan once per artifact. Before promotion use `.claude/skills/production-readiness/SKILL.md` to match the exact revision and artifact to staging results. Reassess schema, configuration and flags. No deployment without explicit approval.
- Rehearse expansion-compatible migrations, restoration and rollback. Record stop thresholds, actionable metrics, traces, logs, owner and recovery steps. Zero requests cannot prove a safe rollout.
