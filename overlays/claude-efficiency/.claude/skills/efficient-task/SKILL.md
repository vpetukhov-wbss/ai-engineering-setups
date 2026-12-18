---
name: efficient-task
description: "Deliver one GitHub issue with minimal context, minimal agents and verifiable quality gates."
---

# One issue, one bounded implementation
1. Inspect `git status`, CLAUDE.md, linked issue/acceptance criteria, nearest analogous feature and existing tests.
2. Write a 5-10 line task packet (goal, invariants, touched paths, tests, unknowns). Read only relevant files, not entire handbooks.
3. Identify the smallest safe change; do not generate alternative architectures for routine fixes.
4. Implement one vertical slice, then run targeted tests. Do not spend tokens narrating every edit.
5. On failure collect concise diagnostics, root-cause before changing unrelated code; cap repeated speculative repair attempts at two.
6. If .claude/quality-gates.json is enabled, run `python3 .claude/hooks/quality_guard.py verify` after the last source change.
7. For sensitive changes request independent *read-only* review; otherwise use diff checklist.
8. Return concise scope, exact checks passed/failed/not tested, blockers, and PR link if created.

**Agent budget:** default zero subagents for a small feature; at most one read-only specialist reviewer when risk justifies it. Never spawn a team just because it exists.

