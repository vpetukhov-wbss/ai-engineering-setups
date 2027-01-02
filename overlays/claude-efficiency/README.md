# Claude Efficiency & Quality Engineering overlay

This overlay is **included by default** in all presets and can be added to existing projects without selecting a stack. Use the [global profile](../../docs/GLOBAL_CLAUDE_PROFILE.md) once per machine for shared rules, skills and model defaults. It does **not** create an unlimited Claude subscription or promise that model output will be perfect.

## What changes

- **Context budget:** read relevant document sections, current requirements, related invariants and source; expand coverage when evidence requires it.
- **Agent budget:** default to no extra agents for small changes; use an independent specialist reviewer or stronger model for high-risk changes.
- **Error policy:** targeted reproduce -> smallest fix -> targeted test -> full required gates; when speculative attempts fail, change the investigation method and continue from evidence or report a concrete blocker.
- **Deterministic quality gate:** a local Python Stop hook checks a receipt based on modified source files and *approved* build/test commands. **No extra LLM call.**
- **Honest limits:** the Stop hook gives one nudge and then permits a turn to end; protected CI and human review are still required for final assurance.

## Installation (per project)

```bash
git clone https://github.com/vpetukhov-wbss/ai-engineering-setups.git
cd ai-engineering-setups
python3 scripts/install.py --efficiency-only --target /path/to/your-app
python3 scripts/install.py --efficiency-only --target /path/to/your-app --apply
```

The existing-project command works for every stack. Use `--preset <name>` for a new stack-specific install. In an existing project, the installer skips conflicting paths: **inspect and manually merge conflicts**; do not use `--overwrite` blindly.

Then open **a terminal in your application repo** (not this upstream repo):

```bash
python3 scripts/activate_quality_hook.py              # preview
python3 scripts/activate_quality_hook.py --apply      # merge hook, preserve existing hooks
```

The activator creates a **disabled** `.claude/quality-gates.json`. Inspect the real project scripts and decide commands, then change `enabled` to `true`. Example:

```json
{
  "version": 1,
  "enabled": true,
  "checks": [
    {"id": "dotnet-build", "argv": ["dotnet", "build", "YourSolution.slnx", "-c", "Release"], "timeout_seconds": 600},
    {"id": "dotnet-test", "argv": ["dotnet", "test", "YourSolution.slnx", "-c", "Release"], "timeout_seconds": 900}
  ]
}
```

For Angular, configure `npm ci` only if installation is intentionally part of your gate; normally use locked dependencies and project-defined `npm run lint`, `npm run test -- --watch=false`, and `npm run build` *only when those scripts exist*. For MAUI/iOS, iOS compilation still requires macOS and Xcode; a green .NET build on Windows is not proof of iOS quality.

```bash
python3 .claude/hooks/quality_guard.py status
python3 .claude/hooks/quality_guard.py verify
```

The hook is triggered automatically only after manual activation in `.claude/settings.json`. It blocks the first Stop attempt when code changed after the last successful verification (unless quality gate is disabled), and **never enters an infinite loop**. It does not execute tests at every Stop; tests run only when you or Claude explicitly invoke `verify`.

## Important limitations and safeguards

- The current Git HEAD, relevant index entries, modified or untracked code/config files, and approved gate configuration bind the receipt. The verifier refuses to certify divergent staged and working source versions because checks run on the working files. The file scope includes native and Razor sources, `.resx` resources and Dockerfiles, but does not assure unchanged regressions or external systems.
- The hook runs in exec form with `${CLAUDE_PROJECT_DIR}`, so it is found from any subfolder of the project. That needs Claude Code 2.1.139 or later ([hooks reference](https://code.claude.com/docs/en/hooks), checked 2027-01-02). Rerun the activator to update an entry that still has the relative path.\n- A check that times out, or a `verify` that is interrupted or terminated, also ends the processes the check started. A process that detaches itself (a daemon, or on Windows one whose parent already exited) can stay behind, and so can all of them when the verifier is killed outright (SIGKILL).\n- Gate commands are explicitly provided by the project owner as **argv arrays**, no shell evaluation. Treat that JSON as executable policy; review it before enabling.
- Receipts are kept under `~/.claude/quality-receipts/` (or `CLAUDE_QUALITY_STATE_DIR`) rather than committed to the project.
- The hook allows an honest BLOCKED/NOT TESTED response after one continuation, even if a gate cannot run. **Do not bypass required CI or approve production just because a receipt exists.**
- Native/iOS signing and release, security pen-testing, production deployment and real data migration require additional evidence and approvals.
- macOS/Linux activation uses `python3`; Windows activation uses `py -3` for the hook. Python 3.10+ and Git are required.
- Existing `.claude/settings.json` is never overwritten by the general installer. The explicit activator makes a local backup when it edits settings.

## Official guidance

[Claude Code hooks](https://code.claude.com/docs/en/hooks) · [Settings precedence](https://code.claude.com/docs/en/settings) · [Context and skills](https://code.claude.com/docs/en/how-claude-code-works) · [Best practices](https://code.claude.com/docs/en/best-practices)
