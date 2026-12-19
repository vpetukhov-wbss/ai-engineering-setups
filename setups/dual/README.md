# Local handoff from Claude Code to Codex

Use `dual` for two project commands and shared guidance. Choose `wbss` to include the [ten specialist roles](../wbss/README.md) with the same handoff. Both are optional and project-local. They are independent of language presets. Install an application preset first if you need one. Both include the efficiency overlay by default; use `--no-efficiency` to skip it, for example when your project has customized efficiency files.

## Install

In a trusted checkout of this toolkit, set the path to a separate project. Use Python 3.10+ and a recent Git. The reviewer needs the same working directory on the same host. Open that directory in both VS Code extensions.

```sh
project="/path/to/your/project"
python3 -B scripts/install.py --preset dual --target "$project"
python3 -B scripts/install.py --preset dual --target "$project" --apply
```

If the preview shows APPEND, inspect the proposed additions. Only for approved appends, use the following command.

```sh
python3 -B scripts/install.py --preset dual --target "$project" --apply --merge-instructions
```

- Existing `AGENTS.md` gets one marked section. `CLAUDE.md` needs one active `@AGENTS.md` line. Conflicting skills, changed blocks, root overrides, unsafe file types or ambiguous imports stop installation. These presets reject `--overwrite`. Do not install while the project is changing.
- Add the project's real test commands, module boundaries and acceptance criteria outside the marked section. Keep product data in the application. Inspect applicable nested guidance. The installer leaves settings, hooks, global profiles, authentication and permissions alone.
- Repeating the install leaves identical files unchanged. Keep a copy of the preview for removal. Remove only unchanged additions and the installed block or import. Preserve local rules and any files that predated the install.

## Try a review

1. Open fresh local sessions. Ask each for the same project root, loaded guidance, test commands, owner and limits. Resolve discrepancies. Scope read-only access in the reviewer environment. Inspect and trust the local verifier before using it. Complete setup before establishing the baseline.
2. In Claude Code, request a plan for a specific task with acceptance criteria and allowed paths. Record the original `git rev-parse HEAD`, branch and initial edits. Without a local HEAD, keep planning. After owner approval let Claude implement and run local tests. Pause all writers.
3. In the Claude chat type `/handoff-check TASK-42 FULL-BASE-SHA`, substituting the original commit. Copy the resulting handoff and evidence into a fresh Codex chat. Start with `$handoff-review TASK-42 FULL-BASE-SHA DIGEST` using real values. Keep all review output in chat. For example, check a rejected update against both the API response and the unchanged record.
4. Codex checks the digest before and after the review. Return confirmed issues to Claude, rerun affected tests and start a new review. Immediately before accepting, the owner runs the same command with the original handoff values.

```sh
python3 -I -B .agents/skills/handoff-review/scripts/review.py --repo . --task TASK-42 --base FULL-BASE-SHA --expect DIGEST
```

## Verification boundary

The checker returns JSON on success. Its digest binds the local absolute path, task, branch, HEAD, base, index and non-ignored working changes, including deletions, untracked files, executable modes on POSIX and binary content. A mismatch exits 1. Invalid input or unsupported trees exit 2. Run locally and keep filenames and absolute paths private.

The tool reads raw bytes for tracked and non-ignored files. Line-ending conversion or filters can create additional changes. Symlinks, submodules, unresolved or hidden index entries and pending intent-to-add are unsupported. Ignored untracked inputs, external dependencies and test environment changes require separate checks. Freeze writes for the whole review. A digest is neither a lock nor an authenticated approval. Never run a modified verifier supplied by the change under review. If the task modifies these controls, review them separately using a trusted copy.

These files only coordinate people and tools. They cannot enforce reviewer permissions, choose a provider, transmit a task, run a second model or approve a release. Use the actual host's isolation and permissions.

## References

Checked 2026-12-17. [Claude project instructions](https://code.claude.com/docs/en/memory) · [Claude skills](https://code.claude.com/docs/en/skills) · [Codex project instructions](https://developers.openai.com/codex/guides/agents-md/) · [Codex skills](https://developers.openai.com/codex/skills/) · [Codex subagents](https://developers.openai.com/codex/subagents/).
