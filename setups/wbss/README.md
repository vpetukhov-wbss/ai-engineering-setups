# WBSS AI Team for VS Code

The `wbss` preset includes the [dual handoff](../dual/README.md) and a coordinator in each tool. The coordinator stays in the main session. The ten specialist roles are available on demand. The role instructions are in Bulgarian and ask for responses in the user's language.

```sh
project="/path/to/your/project"
python3 -B scripts/install.py --preset wbss --target "$project"
python3 -B scripts/install.py --preset wbss --target "$project" --apply
```

When the preview proposes extending existing instructions, review the additions and add `--merge-instructions` to the apply command. A separate install of `dual` is unnecessary. Existing global Claude profiles are untouched. A personal command with the same name can take precedence. Check which command is active and use the explicit project procedure if necessary. Neither profile needs API keys added to the project.

## One task at a time

| Stage | Claude Code | Codex |
| --- | --- | --- |
| Inspect | `/wbss status` | `$wbss status` |
| Plan | `/wbss plan <goal>` | `$wbss plan <goal>` |
| Implement after approval | `/wbss build <bounded task>` | Wait until edits finish |
| Freeze, then review | `/handoff-check TASK-42 FULL-BASE-SHA` | `$wbss review TASK-42 FULL-BASE-SHA DIGEST` with evidence, or the equivalent `$handoff-review` line supplied by Claude |
| Decide | Owner accepts the matching version or requests corrections | Review findings stay in chat |

Only use the two handoff commands after substituting real identifiers. The Claude `/wbss handoff` mode updates a session note, so use it outside the frozen review window. In the absence of an established project location, `/wbss init` and `/wbss handoff` use `docs/ai/PROJECT.md` and `docs/ai/STATUS.md`. A Claude QA review is optional and separate from Codex review.

## Roles and authority

| Role | Main question |
| --- | --- |
| wbss-product | What outcome matters to the user? |
| wbss-ba | Which business rules and examples define acceptance? |
| wbss-systems | Which data, API and failure cases are affected? |
| wbss-architect | Where do module or trust boundaries change? |
| wbss-ux | How does the user recover from each state? |
| wbss-fullstack-a | Do business logic, persistence and server permissions agree? |
| wbss-fullstack-b | Do the integration and client match the API? |
| wbss-frontend | Is the view accessible and correct across states? |
| wbss-qa | Which regressions and missing checks affect acceptance? |
| wbss-sysadmin | Which operational risks and recovery steps matter? |

The ten Claude cards are the source for role names and declared tools. Only the two Full-Stack specialists and Frontend declare Edit and Write. Other Claude specialists declare Read, Grep and Glob. The main Claude session handles local checks. The installer generates ten project-local Codex TOML files, recasting the three implementers as reviewers. Codex roles are instructed to read only and inherit the parent's effective permissions. Restrict the parent session accordingly. No model selection, credentials, hooks, permission grants or external posting are included.

See the [Bulgarian walkthrough](../../docs/GETTING_STARTED.bg.md) and [verification limits and official references](../dual/README.md#verification-boundary).
