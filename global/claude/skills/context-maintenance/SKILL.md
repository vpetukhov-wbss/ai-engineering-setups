---
name: context-maintenance
description: Audit bloated or stale Claude instructions, documentation routing and project memory; use when asked to optimize Claude or when maintaining an oversized memory index.
---

# Maintain context without losing engineering knowledge

1. Check the real checkout, branch, project settings sources, and the memory index. Use /context and /memory in a fresh session for comparable measurements. Report startup context separately from conversation history and usage attribution.
2. Locate large always-loaded files and instructions that require full-document reads. Inspect headings, matching sections, actual code and tests. Preserve mandatory decisions and linked constraints. Route long material by section with expanded reads when the task needs them.
3. For project instructions, propose or make authorized small edits: move framework-specific guidance to path-scoped rules or nested CLAUDE.md, keep root commands and invariants, and check references. Do not duplicate the whole document via imports.
4. For memory, back up the index and affected topic files locally before an authorized change. Keep concise direct links to important architecture, business rules, active work and known issues. Archive resolved history with searchable labels, preserving original entries and detailed notes. Do not infer completion from an old stop point. Verify links; mark unresolved references instead of inventing targets. Never read or rewrite every memory file just to reduce disk size. Worktrees can share memory.
5. For MCP, inspect statuses and scope; keep needed integrations, use per-project toggles for unrelated servers, and retry required slow servers before changing startup timeout. Do not migrate credential-bearing configuration, disable useful skills, expand permissions or print credentials.
6. Validate the changed settings and instruction references. Report actual context changes, conflicts and rollback paths. Compare quality and usage on comparable real tasks; do not promise quota savings.
