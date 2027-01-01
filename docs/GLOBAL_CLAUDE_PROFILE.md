# Global Claude Code efficiency profile

Install once per computer and Claude configuration directory. The profile works across VS Code, Claude Code CLI and other local Claude Code sessions that use that configuration, including existing and future .NET, Angular, Ionic/Capacitor, MAUI and AWS projects. Project instructions and higher-precedence settings still apply.

## Install

Requirements: Python 3.10+, a recent Claude Code supporting per-model effort and independent Ultracode settings (2.1.284+), and a local checkout of this repository. Use a personal configuration outside Git checkouts. Close active Claude sessions before applying settings to avoid concurrent writes.

Windows PowerShell, from the setup repository:

```powershell
py -3 scripts/install-global.py --harden         # preview only
py -3 scripts/install-global.py --apply --harden  # reviewed changes + credential protection
```

macOS/Linux:

```bash
python3 scripts/install-global.py --harden
python3 scripts/install-global.py --apply --harden
```

The installer uses `CLAUDE_CONFIG_DIR` if set, otherwise `~/.claude`. Use `--config-dir <path>` for another local profile. No network calls, packages, global hooks or application source edits are performed. The preview lists paths and actions, never setting values or credential contents. `--harden` is optional and should be included in the preview when you intend to use it.

### What changes

- User settings: Sonnet alias, high effort, Ultracode off. Existing canonical Sonnet/Opus/Fable per-model entries are normalized to high, and entries for the documented current models are supplied. Without a matching saved entry, newer models can use their own default; set effort when selecting a new model. Haiku, custom provider entries, model caps, fallback routes, existing hooks, permissions (unless hardening), and plugin/skill settings remain intact.
- Default custom-agent fallback to Sonnet via `CLAUDE_CODE_SUBAGENT_MODEL`. Explicit agent model choices and per-invocation choices remain available. No force flag is added. Existing forced model environment settings are reported, as are other potential overrides. Use `--keep-models` for custom providers or to preserve your personal saved defaults during updates.
- One concise user-level engineering rule, plus `/efficient-task`, `/failure-root-cause`, `/evidence-review` and `/context-maintenance` available in every project. Existing user-customized instructions and skills are preserved. Unmodified installer-managed global assets can be updated on subsequent runs.
- Known unscoped personal C# rule files (`dotnet-async-concurrency.md` and `dotnet-code-shape.md`) get path patterns if they have no metadata. Their bodies are retained. Already-scoped and custom-frontmatter rules are left intact.
- Memory maintenance: keep a concise index and searchable topic links while preserving decisions and history. No automatic rewriting of existing project memory or documentation. Ask for `/context-maintenance` when an existing project's documentation or memory needs semantic restructuring; use source and current branch evidence.
- Optional hardening removes the exact whole-home Read allow and appends targeted Read/Edit denies for common personal credential locations. Existing unrelated permissions remain. Add another verified credential file with `--deny-path <absolute-path>` along with `--harden`. These rules protect Claude's file tools and some recognizable shell commands; they are not an OS sandbox or a complete secret-access boundary.

If you intentionally use different models in a project, keep the project's explicit settings. Use `/model` and `/effort` for complex tasks (Opus/Fable, higher effort where available, targeted workflows). The profile sets defaults, not caps. The model picker and `/status` show effective choices; environment, project/local and managed settings may take precedence.

## Release review only

Use this independent option for existing .NET projects without changing model defaults, rules, hooks, permissions or project files. From the setup repository on the machine where Claude Code runs, preview and then apply. On Windows replace `python3` with `py -3`.

```bash
python3 scripts/install-global.py --readiness-only
python3 scripts/install-global.py --readiness-only --apply
```

It installs `/production-readiness`, its guide, report template, offline comparison and the read-only `devops-sre` agent. The existing managed-file manifest, backup and rollback apply. Rerun this option to update these files. Regular profile updates leave them alone. A conflict preserves the customized file. Review conflicts and verify the active skill and agent in a fresh session before relying on them.

The .NET project presets already include this workflow. For an older project with a customized command of the same name, compare the [current procedure](../setups/dotnet/.claude/skills/production-readiness/SKILL.md) with the active version. Keep local release policies. Start with `/production-readiness staging suggest`. See the [walkthrough](../setups/dotnet/knowledge/PRODUCTION_READINESS.md) for what each mode can do. No CI or deployment hook is installed.

## Bulk addition to existing project checkouts (optional)

Global instructions already apply without any project copy. To also add the project-level efficiency overlay, including the optional quality hook and receipts template, use a single command for your existing configured repos. Preview first, then repeat with `--apply`. The directory scan is limited to direct child Git checkouts/worktrees that already have a CLAUDE.md or .claude directory. Repeat the flag for additional parent folders, or use `--project <path>` for individual Git checkouts.

```powershell
py -3 scripts/install-global.py --harden --projects-root "D:\Code\DotNet" --projects-root "D:\Code\Frontend"
py -3 scripts/install-global.py --apply --harden --projects-root "D:\Code\DotNet" --projects-root "D:\Code\Frontend"
```

Use actual paths. Project installation is additive. It skips any conflicting existing files, including customized overlay files, `CLAUDE.md`, agents, settings and commands. No repo is checked out, committed, pushed, or deployed. Review Git diffs before committing shared project instructions. New stack installs include the efficiency overlay by default; opt out using `--no-efficiency`. For one existing repo, `scripts/install.py --efficiency-only --target <repo> --apply` adds only the common overlay.

Project settings, business rules, build/test commands, ignored local settings and native deployment targets belong with their respective projects. Activating a quality hook and enabling real gate commands remains a separate, reviewed per-project step. See [quality guide](../overlays/claude-efficiency/README.md).

## Automatic .NET updates

Use this opt-in mode to keep all recognized .NET checkouts in selected workspace folders up to date from the public `vpetukhov-wbss/ai-engineering-setups` main branch. Enabling it means trusting future published Markdown as Claude instructions. For an offline or approval-based workflow use [manual sync](#refresh-dotnet-skills) instead.

Run in a reviewed copy of this repository with Python 3.10+ and a recent Claude Code supporting asynchronous command hooks. Use a stable Python installation. On macOS and Linux replace `py -3` with `python3` and use local paths. For remote development run this on the host where Claude Code and the checkouts live.

```powershell
py -3 scripts/install-global.py --enable-dotnet-auto --projects-root "D:\Code\DOTNET"
py -3 scripts/install-global.py --enable-dotnet-auto --projects-root "D:\Code\DOTNET" --apply
```

- **First run.** Preview performs no writes or network calls. Applying synchronizes the reviewed local pack immediately and adds one asynchronous `SessionStart` command to the selected user settings. Each changed project has its own backup. A separate global backup protects settings and updater files. Existing hooks and unrelated settings remain in place. No model defaults, MCP settings or project hooks are changed. Restart Claude Code and check `/hooks`.
- **Scope.** Repeat `--projects-root` for additional folders in the same command. Re-enabling replaces the list. Once a remote version has been validated, re-enrollment leaves projects on that version until the next refresh. Discovery descends until each Git checkout or worktree boundary, skipping links, junctions and common dependency/build folders. A checkout must already have the .NET setup. This includes newly discovered checkouts on subsequent runs. For a new app install the appropriate preset once. The platform-specific overlay requires its own MAUI guide and a recognized platform skill. A plain .NET app keeps its base MAUI guidance.
- **Timing.** On startup or resume the worker checks at most once per 24 hours, across sessions. It can update files in the current branch of each recognized checkout. Avoid enabling it on workspaces that require frozen instructions. The active session may already have loaded previous definitions. Use a fresh session after an update. There is no polling while Claude is closed.
- **Source and trust.** The worker requests a public HTTPS archive from GitHub without Claude credentials or project data. Only the enrolled Markdown paths are read. The validator, release comparison helper and updater are local pinned copies. The worker never runs newly downloaded scripts or project code. It rejects malformed packs and changed tool policies. The first release of new file layouts, role mappings or installer code requires re-enrollment from a reviewed checkout.
- **Status.** Look under the selected Claude configuration directory (normally `~/.claude`) in `ai-engineering-setups/dotnet-auto/last-run.json` for the attempt time in Unix seconds and result, and `last-run.log` for paths, conflicts and backup locations. The hook does not send the report to Claude. Network or validation failure leaves project files alone. A later startup retries after the daily interval. An unavailable root is logged and skipped. Other available roots can continue. Review any partial write using the checkout backup.
- **Stop.** Run the command below to remove only the managed hook and disable the runner. Wait for in-flight work to finish before restoring a project. The installed files, private status and backups remain available. Use the separate project rollback procedure below to reverse individual changes. A manually edited hook needs manual reconciliation.

```powershell
py -3 scripts/install-global.py --disable-dotnet-auto --apply
```

See the Claude Code documentation for [SessionStart](https://code.claude.com/docs/en/hooks#sessionstart), [background commands](https://code.claude.com/docs/en/hooks#run-hooks-in-the-background) and [subagent skill preloading](https://code.claude.com/docs/en/sub-agents#preload-skills-into-subagents).

## Refresh dotnet skills

This separate mode refreshes existing project-local skills, agents and rules for `dotnet`, `dotnet-maui`, `dotnet-angular` and `dotnet-ionic-angular`. Keep the setup checkout on the revision you want to distribute. Run with Python 3.10+ on the host that owns your Git worktrees. Review the paths before applying.

```powershell
py -3 scripts/install-global.py --sync-dotnet --projects-root "D:\Code\DotNet"
py -3 scripts/install-global.py --sync-dotnet --projects-root "D:\Code\DotNet" --apply
```

On macOS/Linux replace `py -3` with `python3` and use local paths. Supply one or more `--projects-root` values for direct child checkouts, or `--project` for individual Git worktrees. The command performs no Git operations. It never schedules a background process. Rerun after upgrading this setup. Each checkout is independent.

- **Recognition.** Require the project guide `knowledge/DOTNET_CSHARP.md` and at least two recognized .NET entry points. Other checkouts show SKIP. For a first installation use a stack preset. No project settings, memory, hooks, application source or personal model defaults are installed by this mode.
- **Scope.** The 17 entry points, 10 agents, 7 rules, MAUI overlay where present, directly referenced guides and templates, the offline candidate comparison and `scripts/validate-setup.py`. No project scripts run during sync. Use `python3 setups/dotnet/scripts/validate-setup.py --pack-only --target /path/to/checkout` from the trusted setup repository after installation, especially if local settings are ignored.
- **Conflict handling.** A first run recognizes shipped versions by file path and SHA-256 after CRLF normalization, including the original 9fb5c77 pack. Missing files are added on first adoption. Later runs use the last per-checkout receipt under the config directory in `ai-engineering-setups/dotnet/`. An edited or subsequently removed file stays as found. A dependency conflict defers dependent skills, agents and rules. Other safe changes can still apply. Exit 0 means no errors or conflicts, 1 means preserved conflicts, 2 means an error. Read the report for skipped projects. Keep private customizations local when comparing a conflict, for example with `git diff --no-index -- <project-file> <setup-file>`.
- **Verification.** Review the changes and untracked files in each project. No commit, push or deployment is performed. Avoid concurrent editors during sync. Writes replace individual files atomically. An interrupted group can be partially applied. Keep the printed backup path.
- **Restore.** Use the same config directory, checkout and setup revision. The installer checks the backup, project identity and every affected file before restoring. Later edits block restoration. Newly added files are removed only when unchanged. Empty directories can remain.

```powershell
py -3 scripts/install-global.py --sync-dotnet --project "D:\Code\DotNet\MyApp" --rollback "<printed-backup-path>"
py -3 scripts/install-global.py --sync-dotnet --project "D:\Code\DotNet\MyApp" --rollback "<printed-backup-path>" --apply
```

For maintainers, keep earlier normalized digests in [dotnet-baselines.json](../scripts/dotnet-baselines.json) when shipping changed files so that an existing project can skip intermediate releases even without a receipt. Use only hashes of known upstream releases. Keep project names and local content out of the registry.

## MCP and memory

Do not copy a personal `.claude.json`, OAuth state, passwords or project-specific MCP definitions into a repository. The installer leaves all MCP connections and plugin/skill switches unchanged. Use project toggles in `/mcp` to skip unrelated servers. For required slow connections, retry and isolate the cause first; an explicit `--mcp-timeout-ms 60000` sets a user-wide startup timeout only if needed. Avoid a machine-wide increase for one permanently broken server.

A new worktree can lack ignored project settings, and worktrees of one repository can share auto-memory. Check `/status` and `/memory`. Retain restrictive local settings and configure only the necessary integrations. The disk size of the memory directory is separate from the automatically loaded index size.

## Update and rollback

After reviewing upstream changes, `git pull --ff-only` and rerun the global installer preview/apply. You do not need to configure every repo again. The local manifest identifies unmodified installer-owned assets; customized files are reported as conflicts and preserved. Use `--keep-models` when you only want the updated guidance and skills.

Every changed global file is backed up under the selected config directory's `backups/ai-engineering-setups-*`. It may contain private settings; never share or commit it. The installer checks for concurrent edits and writes files atomically. To reverse a particular install, use the exact reported backup directory:

```powershell
py -3 scripts/install-global.py --rollback "<backup-directory>"
py -3 scripts/install-global.py --rollback "<backup-directory>" --apply
```

Restore only files that still match the installed hashes. Later user edits are reported and preserved. Project copies are additive and outside the global rollback; review or discard those Git changes individually, taking care to preserve unrelated work. Restart Claude sessions and use `/status`, the model/effort picker, `/memory`, and `/context` in a fresh session. Measure quality, time, corrections and quota usage per comparable completed task. The profile cannot guarantee a quota reduction or error-free output.

## Official reference

- [Settings and precedence](https://code.claude.com/docs/en/settings)
- [Settings reference and modelSettings](https://code.claude.com/docs/en/settings-reference)
- [Model configuration](https://code.claude.com/docs/en/model-config)
- [Subagents](https://code.claude.com/docs/en/sub-agents)
- [Memory and rules](https://code.claude.com/docs/en/memory)
- [Permissions](https://code.claude.com/docs/en/permissions)
- [MCP configuration](https://code.claude.com/docs/en/mcp)
