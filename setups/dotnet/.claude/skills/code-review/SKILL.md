---
name: code-review
description: "Review a .NET PR, commit or local diff read-only. Report verified regressions, severity and test gaps."
---

# Review a change

## Workflow

1. Identify the requested scope, acceptance criteria and applicable repository rules. Keep the review read-only. Do not edit, stage, switch branches, post comments or merge.
2. Select the comparison below. List affected paths, then read the actual patch and relevant callers, tests and contracts at the reviewed revisions. Check renamed, deleted and omitted files. For missing history or mixed local changes see **Review boundaries** in `knowledge/VERIFICATION_PRACTICES.md`.
3. Trace an affected input through authorization, domain transition, persistence, downstream effects and response. Check data loss and tenant isolation first, then retry/concurrency, public compatibility, EF query shape, resource lifetimes, architecture and test gaps.
4. For significant async changes apply `/async-concurrency-review` and the relevant checklist in `knowledge/ASYNC_AWAIT_CONCURRENCY.md`. Check for abandoned tasks, shared DbContext, cancellation and unbounded queues.

## Decisions

- **PR** — pin base and head commit IDs from the PR. Verify a single common ancestor with `git merge-base --all "$BASE_SHA" "$HEAD_SHA"`. Inspect `git diff --no-ext-diff --no-textconv "$BASE_SHA...$HEAD_SHA"` or the complete provider patch for those revisions. A clean checkout says nothing about committed changes.
- **Commit** — inspect `git show "$COMMIT_SHA"` for an ordinary commit. For a merge state the chosen parent and compare it explicitly.
- **Local** — review staged (`git diff --cached`), unstaged (`git diff`) and new files (`git ls-files --others --exclude-standard`) separately. Read relevant permitted new files without staging.
- Separate a newly introduced regression from pre-existing behavior. Omit speculative findings, style preferences and unnecessary pattern requests.

## Example

A no-backorders PR changes `CanSell` from `count > 0` to `count >= 0`. Verify the sale actually depends on this branch and no later guard rejects it. If reachable, show how zero stock admits a sale. Restore the strict comparison and test rejection at 0 and success at 1.

## Verification

Run safe repository checks only for the revision being reviewed when permitted. A diff stat and whitespace check cannot establish correct behavior. Check migrations, older clients, flags, telemetry and rollback. Recheck the head before a verdict and identify any stale evidence.

## Output

Start with the exact scope. Use `templates/PR_REVIEW.md`. Sort Blocker, High, Medium, Low. Give each finding a path and line, failure sequence, impact, smallest fix and regression test. List commands, observed results and exclusions. Say “No findings identified” for a clean assessed scope. Use **Cannot verify** if the required comparison is unavailable.
