# Model and Context Budget — Claude Code

This is guidance for **reducing avoidable usage**, not a way to increase subscription quotas or guarantee correctness. Verify current model availability and settings using the installed CLI; do not hardcode a model ID in a public repo.

## Default routing (manual / owner-approved)

| Task | Suggested starting point | Escalate when |
|---|---|---|
| Small known-file fix, DTO, UI copy, docs | Sonnet, low/medium effort | Test fails for non-obvious reasons |
| Regular .NET/Angular feature | Sonnet, medium effort | Cross-boundary design or difficult concurrency |
| High-risk architecture, distributed systems, auth, subtle defects | Opus, high effort | Already chosen; keep scope bounded |
| Code review | One read-only reviewer, Sonnet or Opus by risk | Clear security/concurrency risk |
| Search/recon | Built-in file tools and relevant grep/rg | Too many unrelated modules |

Do not switch models repeatedly inside a long thread: provider model caches differ and the next request may be costlier. For independent tasks, create **new sessions**, preserving facts in issue/spec files rather than chat history.

## Context rules
- Begin with one issue/acceptance criteria and nearest comparable implementation.
- Read file paths and relevant ranges first. Avoid pasting the whole repository, enormous logs, all docs or full `node_modules` contents.
- Keep permanent product facts concise in application CLAUDE.md; put large reference material in on-demand skills.
- For a small fix default to zero extra subagents; launch one independent reviewer only when risk justifies it.
- Check `/context`, `/mcp`, `/usage`, `/model` and `/effort` in Claude Code; `/doctor` diagnoses environment problems. Disable unused MCP servers in that project rather than globally if another project needs them.
- Use `/clear` between unrelated work. If the task is still active and history becomes large, `/compact` with a specific preservation focus.
- Keep tool outputs concise: path + actual failure summary + relevant stack lines, not thousands of build log lines.
- Never hide a quality failure to reduce token usage. Quality gates are local deterministic scripts with no additional model call.

## Bounded failure loop
1. Capture exact command and failing assertion.
2. Form one causal hypothesis; run one targeted verification.
3. Make the smallest fix and rerun the failing test.
4. After two failed speculative hypotheses switch to root cause analysis or report a blocked state instead of expanding changes.

## Non-goals
No automatic subscription quota evasion, no opportunistic second subscription/API key, no hidden background agents, no unbounded `/goal` loops, and no claim that code is production-ready based on a single local test.

## Original references
- https://code.claude.com/docs/en/how-claude-code-works
- https://code.claude.com/docs/en/best-practices
- https://code.claude.com/docs/en/settings
- https://code.claude.com/docs/en/hooks
