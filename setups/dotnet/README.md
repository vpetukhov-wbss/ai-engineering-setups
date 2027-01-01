# .NET Engineering Intelligence — Claude Code setup

A project-agnostic, original synthesis of public engineering guidance from Milan Jovanović, Nick Chapsas, Anton Martyniuk, Derek Banas, Hassan Habib, and Microsoft Learn. Researched 2026-10-25. **Not a verbatim copy of copyrighted tutorials, paid courses or books.** It is a practical, opinionated starter system, not proof that every publication from all six authors was reviewed.

## Install in an existing repository
1. Unzip. Copy `CLAUDE.md`, `.claude/`, `knowledge/`, `templates/`, `scripts/`, and `examples/` into the repository root. **Review existing files before overwriting** any `.claude/` or `CLAUDE.md`.
2. Edit `CLAUDE.md` section **Project facts** with business domain, solution path, frameworks, tests and hosting. Keep it concise.
3. Read `.claude/settings.json` and confirm the deny rules suit the environment. Do not put secrets in Claude instructions.
4. From the repository root, launch `claude`, then use `/requirements-to-solution <business requirement>` or `/architecture-decision <problem>`; use `/code-review` after implementation.
5. After adopting, run `bash scripts/quality-gate.sh` and `python3 scripts/validate-setup.py`. Quality gate will skip non-existent solutions and tell you what was not checked.
6. For global, cross-project reuse copy the *generic* content to `~/.claude/` deliberately; keep project-specific files inside each repo.

## Skill workflows and upgrades

The [17 entry points](.claude/skills) each give a workflow, decision criteria, worked example, verification and output. Read only the technical section needed for the active task. For example, start with `/efcore-data` for a competing write and use the stock reservation example in [Data operations](knowledge/DATA_OPERATIONS.md#stock-reservation). For an authorization test use the [access matrix](knowledge/VERIFICATION_PRACTICES.md#authorization-matrix). For an offline account switch use [Account changes](knowledge/APPLICATION_DECISIONS.md#account-changes).

For existing projects use the [bulk skill update](../../docs/GLOBAL_CLAUDE_PROFILE.md#refresh-dotnet-skills). Run `python3 scripts/validate-setup.py --pack-only` from the project to verify the installed .NET pack. The full validator also expects local settings, project instructions, agents and rules. [Evaluation prompts and scoring key](../../tests/dotnet-scenarios.md) stay in the setup repository.

## Agent routing

Delegate a focused question only when independent evidence or specialist context justifies a separate session. Supply scope, revision, constraints and relevant evidence. Retain integration and verification in the main session. Each agent preloads one workflow. No broad Skill or delegation tool is added. An agent's narrower permission boundary always applies. Pass diffs and command output to read-only reviewers.

| Agent | Primary workflow | Tools |
| --- | --- | --- |
| `blazor-ui-engineer` | `/blazor-ui` | Scoped implementation |
| `code-reviewer` | `/code-review` | Read only |
| `devops-sre` | `/production-readiness` | Read only |
| `dotnet-implementer` | `/dotnet-feature` | Scoped implementation |
| `maui-engineer` | `/maui-mobile` | Scoped implementation |
| `performance-investigator` | `/performance-review` | Read only |
| `product-analyst` | `/requirements-to-solution` | Read only |
| `qa-automation` | `/test-strategy` | Scoped implementation |
| `security-auditor` | `/security-review` | Read only |
| `solution-architect` | `/architecture-decision` | Read only |
| `maui-desktop-engineer` | `/maui-desktop-release` | Scoped implementation |
| `maui-mobile-architect` | `/maui-app-architecture` | Read only |
| `maui-platform-android` | `/maui-android-release` | Scoped implementation |
| `maui-platform-apple` | `/maui-ios-release` | Scoped implementation |
| `maui-release-engineer` | `/production-readiness` | Read only |
| `maui-ui-qa` | `/maui-ui-quality` | Read only |

The last six roles require the MAUI overlay. Sonnet is the explicit default for these agents. Review live model selection in `/tasks`. Read-only roles have Read, Grep and Glob. Implementation roles also have Edit, Write and Bash for assigned changes and approved checks. A task assignment does not authorize publication, infrastructure changes or credential access. For cross-project updates see [automatic setup](../../docs/GLOBAL_CLAUDE_PROFILE.md#automatic-net-updates).

## What lives where?
- `CLAUDE.md`: always-on compact operating contract, not a textbook.
- `.claude/rules/`: path-scoped language and framework rules.
- `.claude/skills/`: on-demand step-by-step playbooks invoked as `/skill-name`.
- `.claude/agents/`: optional delegated specialists (main Claude coordinates; no parallel agent requirement for simple work).
- `knowledge/`: detailed playbooks with source traceability.
- `templates/`: reusable business briefs, ADRs, plans, review and release evidence.
- `scripts/`: explicit deterministic checks (no unsafe post-edit execution installed by default).

## Release readiness (2026-12-21)

Start with `/production-readiness staging suggest` for a read-only review. Switch to `check` for permitted local tests. Use `/production-readiness staging implement R10-1` only if that finding belongs to the current review. Repeat the checks on the rebuilt candidate. Before promotion, use `/production-readiness production check` with CI, staging and approval evidence.

The [guide](knowledge/PRODUCTION_READINESS.md) includes failure exercises, a worked example and an optional [offline comparison](.claude/skills/production-readiness/check_candidate.py). The [report](templates/RELEASE_CHECKLIST.md) separates blockers from missing proof. The [reviewer](.claude/agents/devops-sre.md) stays read-only. Deployment and production approval remain with the operator.

## Distributed locking and cross-instance correctness (2026-12-04)
- [Distributed locking with Redis/PostgreSQL, external idempotency and stale-lock protection](knowledge/DISTRIBUTED_LOCKING.md): original synthesis of Anton Martyniuk's article, including multi-replica failures and a two-instance test matrix.
- [Path-scoped rule](.claude/rules/dotnet-distributed-locking.md) and `/distributed-lock-review` skill. A distributed lock is **not** exactly-once; prefer unique constraints/atomic state changes/outbox when sufficient.

## Async/await and concurrency guidance (2026-10-30)
- [Async/await, cancellation and bounded-concurrency playbook](knowledge/ASYNC_AWAIT_CONCURRENCY.md): original, source-checked synthesis of public Aram Tchekrekjian guidance and Microsoft .NET documentation. The specific new seven-point post is not quoted because its full text was not independently retrieved.
- [Path-scoped Claude rule](.claude/rules/dotnet-async-concurrency.md) applies to C#, Razor, MAUI code.
- Use `/async-concurrency-review` for fault, cancellation, EF Core parallelism, service-lifetime and background-work reviews.

## Typical lifecycle
**Business ask → clarify only critical unknowns → architecture options & tradeoffs → accepted decision/ADR → thin vertical slice → tests → quality gate → security/performance review → CI/CD & rollout → evidence-based completion.**

### Commands
- `/requirements-to-solution` — turn requirements into bounded use cases, quality attributes, acceptance criteria, and a proposal.
- `/architecture-decision` — compare architectural alternatives and draft an ADR.
- `/dotnet-feature` — implement an isolated slice with tests and guardrails.
- `/efcore-data` — review database schema, consistency, query plans and EF Core.
- `/blazor-ui` and `/maui-mobile` — framework-specific UI workflows.
- `/test-strategy` — tests by failure mode and layer.
- `/code-review` — prioritized evidence-based PR review, no editing.
- `/security-review`, `/performance-review`, `/delivery-infrastructure`, `/production-readiness` — specialized audit/planning.
- `/debug-incident` — systematic bug/production issue investigation.
- `/simplify-design` — KISS/DRY/YAGNI refactoring without cosmetic churn.

## Principles of arbitration
The authors are different voices, not one canon. For example Hassan Habib's The Standard prescribes Brokers → Services → Exposers; Milan and Anton often frame code as Clean Architecture / Vertical Slices. **Do not merge all layers indiscriminately**. Choose one primary organizing model and borrow cross-cutting ideas where compatible. See `knowledge/AUTHOR_COMPARISON.md`.

## Proof and limits
Source anchors: `knowledge/SOURCES.md`; rules and tradeoffs: `knowledge/`. Version-sensitive claims must be checked against the current SDK/repository during execution. Paid content is not included. No automatic production deploy, database migration, secret read, force push or infrastructure destroy is authorized.
