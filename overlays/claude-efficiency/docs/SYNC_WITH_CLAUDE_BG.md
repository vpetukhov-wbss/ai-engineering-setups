# Инструкция за синхронизация на Claude Code (VS Code) с AI Engineering Setups

**Източник на истината:** https://github.com/vpetukhov-wbss/ai-engineering-setups (branch `main`). ChatGPT и Claude **нямат споделена жива сесия**; общото Git хранилище, PR-ите, CI и спецификациите са механизмът за синхронизация.

## 1. Какво да направиш в Claude Code

Отвори **локалния проект, който искаш да обновиш**, във VS Code и постави текста по-долу в Claude Code. Не е необходимо да копираш всички файлове ръчно.

### COPY TO CLAUDE CODE (English)

```text
Synchronize THIS application repository with the current version of:
https://github.com/vpetukhov-wbss/ai-engineering-setups (main)

Goal: reduce needless Claude token consumption and repeated code defects, without changing application behavior.

1. Inspect git status and active branch first. Preserve every uncommitted user change. Create a dedicated branch for setup integration; do not force-push, delete existing rules, or use --overwrite.
2. Identify our actual technologies from package.json, *.sln[x], *.csproj, native projects and repo configuration. Select exactly one base preset:
   dotnet | dotnet-angular | dotnet-maui | angular | ionic-angular | dotnet-ionic-angular
   Use aws-agentic-ai only if this repository really is an AWS agent project.
3. Pull or clone the upstream ai-engineering-setups repository to a separate safe workspace. Inspect its README, overlays/claude-efficiency/README.md and docs/SYNC_WITH_CLAUDE_BG.md.
4. Preview installation (replace PRESET and APP_PATH):
   python3 <SETUPS_REPO>/scripts/install.py --preset PRESET --overlay efficiency --target APP_PATH
   Review NEW/UNCHANGED/CONFLICT. Apply without overwriting existing files:
   python3 <SETUPS_REPO>/scripts/install.py --preset PRESET --overlay efficiency --target APP_PATH --apply
5. Manually reconcile conflicts and integrate the concise efficiency rules with the project's existing CLAUDE.md. Preserve all app-specific architecture and product constraints. Do NOT blindly replace settings.json or existing hooks.
6. In THIS application's root, preview and then explicitly merge the optional deterministic Stop hook:
   python3 scripts/activate_quality_hook.py
   python3 scripts/activate_quality_hook.py --apply
   Inspect the backup and resulting .claude/settings.json. The hook must preserve existing deny rules and hooks.
7. Inspect real installed SDKs, package scripts, existing CI and test projects. Configure .claude/quality-gates.json with ONLY verified local read-only build/lint/test commands. It starts disabled; enable only after validation. Never put secrets, deploy commands or destructive migrations in quality checks.
8. Execute:
   python3 .claude/hooks/quality_guard.py status
   python3 .claude/hooks/quality_guard.py verify
   If environment or toolchain prevents running a check, report BLOCKED / NOT TESTED. Do not claim green status.
9. Confirm /status in Claude Code lists expected project settings, and check /context to reduce irrelevant memory/MCP overhead. Keep 1 issue per focused session, use /efficient-task by default, /failure-root-cause for repeated errors, and /evidence-review for a real review. Do not launch many agents for routine work.
10. Run actual project test/build checks and review git diff; do not create unrelated product code, upgrade SDKs, change secrets or deploy anything.
11. Open a PR containing only the setup integration after test evidence is collected. Do not merge until the user reviews and CI passes. Report: selected preset, changed files, conflicts preserved, quality commands, exact results, unresolved issues and PR link.

Important: source-of-truth synchronization is through Git commits / PRs. You cannot communicate live with ChatGPT directly. If you have recommendations for improving the common setup, propose changes as a PR to ai-engineering-setups and share the link, instead of editing the central setup silently.
```

## 2. Работа след синхронизация

- Започвай една задача от GitHub Issues в нова целева сесия, а не дълга история с много различни задачи.
- За малък fix: 0 subagents. За рискова функционалност: 1 независим reviewer. Multi-agent teams само когато независимите задачи реално го оправдават.
- Не искай от Claude да „прегледа целия проект“ всеки път. Подай Issue + релевантна директория + acceptance criteria.
- В края изисквай реални build/test резултати и подписана от CI проверка, не просто „Done“.
- При две неуспешни хипотези: анализ на root cause вместо безкрайни поправки.

## 3. Кога пак да използваш ChatGPT

Изпрати ми PR линк и конкретен проблем или измерим резултат. Ще мога да прегледам GitHub промените и да предложа актуализация на общата конфигурация. Не споделяй токени, сертификати, `.env` файлове или клиентски тайни.
