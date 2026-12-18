---
name: evidence-review
description: "Independent read-only verification against acceptance criteria and command outputs."
---

# Evidence-based finish review
1. Read issue scope, `git diff` and the nearest relevant code/tests.
2. Check logic errors, boundary conditions, tenancy/authorization, concurrency/idempotency and API compatibility first.
3. For each finding cite file/line, impact, failure scenario and the smallest correction. No speculative nits.
4. Validate that acceptance criteria are covered and mandatory gates were executed *after* the latest code modification.
5. Check `python3 .claude/hooks/quality_guard.py status` when this overlay is installed. A valid receipt is local evidence only, not a CI or device-test substitute.
6. Output PASS / FAIL / NOT TESTED per verification dimension, with concrete evidence and limitations.
7. Do not run costly parallel teams or edit code from this reviewer role.

