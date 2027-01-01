---
paths:
  - "**/*Worker.cs"
  - "**/*BackgroundService.cs"
  - "**/*HostedService.cs"
  - "**/*Job.cs"
  - "**/*Scheduler.cs"
  - "**/*Dispatcher.cs"
  - "**/*Outbox*.cs"
  - "**/*DistributedLock*.cs"
  - "**/*Seeder.cs"
  - "**/Jobs/**/*.cs"
  - "**/Workers/**/*.cs"
  - "**/compose*.yaml"
  - "**/compose*.yml"
  - "**/docker-compose*.yaml"
  - "**/docker-compose*.yml"
---

# Coordination across instances

- For shared work or replica changes, identify the invariant, tenant, contention key and possible replay. Use `.claude/skills/distributed-lock-review/SKILL.md` for ownership or external dispatch. Skip lease design for independent work.
- Prefer constraints, conditional transitions or durable claims where they suffice. In-process locks protect one process. A lease alone cannot prevent repeated effects.
- Justify any shared lock against existing infrastructure. Check pooling, failover, key scope, acquisition budget, loss observation, release and metrics. Adding Redis or a lock dependency requires a project decision.
- Commit durable intent before remote I/O. Use a stable downstream operation key across attempts and a changing ownership generation to reject stale writes. Avoid holding a transaction across HTTP. Reconcile unknown outcomes before retrying.
- Test two instances, lease loss, takeover and a crash after external acceptance. Check both persisted state and downstream effects.
