<div align="center">

# AI Engineering Setups

### From requirements to production-ready software — with reusable AI engineering playbooks.

**Claude Code · Codex · .NET / C# · Angular · Ionic / Capacitor · Blazor · .NET MAUI · iOS · Android · Windows · macOS**

[Get started](#quick-start) · [Global installation](docs/GLOBAL_CLAUDE_PROFILE.md) · [Available setups](#available-setups) · [MAUI guide](overlays/maui-cross-platform/README.md) · [Angular guide](setups/angular/README.md) · [Ionic Capacitor guide](overlays/ionic-angular-capacitor/README.md) · [Efficiency & Quality](overlays/claude-efficiency/README.md) · [Engineering principles](#engineering-principles) · [Contribute](CONTRIBUTING.md)

</div>

---

## Why this repository exists

AI can generate code quickly. Shipping software requires more: understanding business constraints, choosing sensible architecture, handling failure modes, reviewing changes, proving behavior with tests, and delivering safely.

**AI Engineering Setups** is a versioned collection of **instructions, skills, agents, templates, checklists, and reference material** for AI-assisted software teams. Each setup is designed to be *adopted by an existing codebase*, not to impose a giant framework.

> **Guiding principle:** Prefer the simplest maintainable solution that meets the actual requirements. Use **KISS · DRY · YAGNI**. Make architecture decisions explicit, measure performance, and never report unexecuted checks as passing.

### What you get

| Capability | How it helps |
| --- | --- |
| **Engineering contract** | Concise project rules in `CLAUDE.md`, including quality, security, and delivery guardrails. |
| **On-demand skills** | Repeatable workflows for requirements, architecture, features, reviews, testing, deployment and release. |
| **Specialist agents** | Focused roles for architecture, .NET, UI, MAUI, security, QA and operations. |
| **Path-scoped rules** | Technology conventions loaded only when relevant files are in scope. |
| **Traceable knowledge** | Original summaries of patterns and public documentation, with source links. |
| **Safe installation** | Preview changes first; the installer never overwrites existing files without an explicit flag. |

## Available setups

| Preset | Focus | Status |
| --- | --- | --- |
| **[`dual`](setups/dual/)** | Shared project guidance, Claude implementation handoff and a version-bound Codex review. | Opt-in |
| **[`wbss`](setups/wbss/)** | Includes `dual` and ten WBSS roles for Claude Code and Codex. | Opt-in |
| **[`dotnet`](setups/dotnet/)** | ASP.NET Core, C#, EF Core, DDD/CQRS choices, Clean/Vertical Slice approaches, Razor, Blazor, DevOps, testing and reviews. | Included |
| **[`aws-agentic-ai`](setups/aws-agentic-ai/)** | AWS agent workflows, RAG/context engineering, multi-tenant agent security, durable serverless orchestration, evaluation and cost controls. **Opt-in**; does not change your current cloud or local model provider. | Included |
| **[`dotnet-maui`](overlays/maui-cross-platform/)** | All of `dotnet`, plus native MAUI XAML/MVVM, iOS, Android, macOS (Mac Catalyst), Windows (WinUI), Blazor Hybrid, offline sync, signing, tests and store releases. | Included |
| **[`angular`](setups/angular/)** | Angular + TypeScript, standalone UI, signals/RxJS, typed API, testing and security. | Included |
| **[`dotnet-angular`](setups/angular/)** | ASP.NET Core backend and Angular frontend combined preset. | Included |
| **[`ionic-angular`](overlays/ionic-angular-capacitor/)** | Angular + Ionic UI and Capacitor iOS/Android, native plugins, offline sync, auth, push, PWA and store delivery. | Included |
| **[`dotnet-ionic-angular`](overlays/ionic-angular-capacitor/)** | .NET + Angular + Ionic/Capacitor mobile engineering in one repository. | Included |
| **[Efficiency](overlays/claude-efficiency/)** | Context-aware workflows and optional deterministic local quality receipts. Included with every preset by default. | Included |
| **[Global profile](docs/GLOBAL_CLAUDE_PROFILE.md)** | One-time user-level defaults, common rules and skills for existing and future projects. | Included |
| `devops-homelab` | Ansible, Jenkins, Docker, source control, secure deployment, monitoring. | Planned; not included |
| `autonomous-delivery` | GitHub Projects orchestration, isolated workers, PR/CI gates, resumable issue processing. | Planned; not included |

### How the pieces fit together

```mermaid
flowchart TD
    A[Business requirements & acceptance criteria] --> B[Choose setup / profile]
    B --> C[Claude Code + project CLAUDE.md]
    C --> D[Architectural options + ADR]
    D --> E[Small, testable implementation]
    E --> F[Unit, integration & platform tests]
    F --> G[Independent security / code review]
    G --> H[CI + staging verification]
    H --> I[Human-approved production release]
```

This is a **toolkit**, not an autonomous orchestrator. These files do not automatically open GitHub issues, approve PRs, run store releases or run Claude 24/7.

## Quick start

**Requirements:** Python 3.10+ for the optional installer; Claude Code installed separately; the SDKs/toolchains used by your target project. Installing a setup does *not* install .NET, Xcode or Android SDK.

Clone this repository:

```bash
git clone https://github.com/vpetukhov-wbss/ai-engineering-setups.git
cd ai-engineering-setups
```

The repository is publicly accessible at the URL above. If you downloaded its ZIP, open the extracted folder.

### One-time global efficiency profile (recommended)

Run from this repository on each development machine. It applies to every Claude Code project sharing that local configuration, and preserves locally customized instructions.

```powershell
# Windows
py -3 scripts/install-global.py --harden
py -3 scripts/install-global.py --apply --harden
```

```bash
# macOS / Linux
python3 scripts/install-global.py --harden
python3 scripts/install-global.py --apply --harden
```

The installer creates private backups, installs common skills/rules, and normalizes model defaults without limiting higher effort or explicit specialist models. Use `--projects-root <parent>` (repeatable) to add the project overlay in bulk to configured direct child Git checkouts. Existing files are preserved. See the [complete global setup, update and rollback guide](docs/GLOBAL_CLAUDE_PROFILE.md).

### Before deploying .NET services

Use `/production-readiness staging suggest` to identify release risks without running commands. Use `/production-readiness staging check` for approved local checks and `/production-readiness production check` to compare the candidate with the artifact tested in staging. Only `implement` with explicitly selected findings requests edits. The workflow never deploys.

All four .NET presets include the [review guide and worked example](setups/dotnet/knowledge/PRODUCTION_READINESS.md), [checklist](setups/dotnet/templates/RELEASE_CHECKLIST.md) and read-only review by `devops-sre`. For existing projects use the [optional personal installation](docs/GLOBAL_CLAUDE_PROFILE.md#release-review-only) or follow the [Bulgarian VS Code steps](docs/GETTING_STARTED.bg.md#преди-деплой-на-net-приложение).

### Keep .NET skills, rules and agents in sync

The base pack includes 10 agents and 7 rules. The MAUI overlay adds 6 agents and 6 rules. Each role preloads one primary skill. Advisory agents use only Read, Grep and Glob. See [role assignments](setups/dotnet/README.md#agent-routing).

For [automatic updates](docs/GLOBAL_CLAUDE_PROFILE.md#automatic-net-updates), preview `python3 scripts/install-global.py --enable-dotnet-auto --projects-root /path/to/checkouts`. Add `--apply` to sync now and register one user-level Claude Code SessionStart hook. It checks public main for compatible Markdown updates at most once per day on startup or resume. [Bulgarian instructions](docs/GETTING_STARTED.bg.md#автоматично-обновяване-на-net-проекти).

### Manual .NET refresh

The four .NET presets share [17 procedures](setups/dotnet/.claude/skills) with decision criteria, worked examples and verification. Additional examples live in the [technical guides](setups/dotnet/knowledge). Use the [51 evaluation cases](tests/dotnet-scenarios.md) to compare answers in separate sessions.

From this repository, preview `python3 scripts/install-global.py --sync-dotnet --projects-root /path/to/checkouts`. Add `--apply` after reviewing the plan. On Windows use `py -3`. This opt-in mode leaves user settings, permissions, hooks and application code alone. It updates recognized copies, reports custom files and keeps a private backup per changed checkout. See [recognition, conflicts and restore](docs/GLOBAL_CLAUDE_PROFILE.md#refresh-dotnet-skills) or the [Bulgarian instructions](docs/GETTING_STARTED.bg.md#обновяване-на-17-те-net-умения).

### Stack presets

**Preview** a .NET setup installation into an existing application:

```bash
python3 scripts/install.py --preset dotnet --target /path/to/your-project
```

**Preview** Angular-only or .NET + Angular profiles:

```bash
python3 scripts/install.py --preset angular --target /path/to/angular-app
python3 scripts/install.py --preset dotnet-angular --target /path/to/fullstack-app
```

**Preview** Ionic Angular + Capacitor or .NET + Ionic Angular:

```bash
python3 scripts/install.py --preset ionic-angular --target /path/to/ionic-app
python3 scripts/install.py --preset dotnet-ionic-angular --target /path/to/fullstack-ionic-app
```

**Preview** the AWS agentic AI setup (standalone, not required for local Qwen):

```bash
python3 scripts/install.py --preset aws-agentic-ai --target /path/to/agent-project
```

**Preview** the full .NET + MAUI profile:

```bash
python3 scripts/install.py --preset dotnet-maui --target /path/to/your-project
```

**All presets include the efficiency overlay by default.** Use `--no-efficiency` to opt out. For an existing configured repository, add just the efficiency files:

```bash
python3 scripts/install.py --efficiency-only --target /path/to/your-project
python3 scripts/install.py --efficiency-only --target /path/to/your-project --apply
# Then, from the target project directory:
python3 scripts/activate_quality_hook.py     # preview
python3 scripts/activate_quality_hook.py --apply
# Review .claude/quality-gates.json, add real commands, enable it explicitly
```

[Read the efficiency and quality guide](overlays/claude-efficiency/README.md). Nothing is enforced until you explicitly configure the app-specific checks. The hook does not consume LLM tokens and avoids infinite retry loops. CI remains the source of truth.

**Apply** only after reviewing the plan:

```bash
python3 scripts/install.py --preset dotnet-maui --target /path/to/your-project --apply
```

For the language and platform presets above the installer will **skip conflicting files** by default. It will **not** replace your existing `CLAUDE.md`, `.claude/settings.json`, or any other existing file. Inspect conflicts and merge them manually. A deliberately explicit `--overwrite` exists for disposable test repositories only; **back up and review your changes first**.

To add an independent Codex review to a project, preview `python3 -B scripts/install.py --preset wbss --target /path/to/your-project`. Choose `dual` for the same workflow without the specialist roles. Both presets include the efficiency overlay unless you select `--no-efficiency`, stop on conflicts, reject `--overwrite` and require `--apply --merge-instructions` to append to existing guidance. See the [VS Code workflow](setups/dual/README.md) and [Bulgarian quick start](docs/GETTING_STARTED.bg.md).

For the MAUI example above, from your application repository:

```bash
claude
# In Claude Code:
# /requirements-to-solution <your business requirements>
# /maui-app-architecture <cross-platform application brief>
# /maui-feature <feature requirements>
# /maui-device-test <feature or release scope>
```

If your project already has a `CLAUDE.md`, copy the relevant guidance from [`MAUI_CLAUDE_APPEND.md`](overlays/maui-cross-platform/MAUI_CLAUDE_APPEND.md) into it. This is **not automatically appended**, to preserve ownership of your existing instructions.

### Global vs. per-project

Install the global profile once for shared behavioral guidance and model defaults. Stack presets and project-specific business rules, commands, MCP configuration and optional quality checks remain with each application. Do not copy private memory or credentials between repositories.

## Repository map

```text
ai-engineering-setups/
├── README.md                     # Project overview and installation
├── LICENSE                       # MIT license for original repository material
├── CONTRIBUTING.md               # Changes, validation and source attribution
├── SECURITY.md                   # Safe publication and reporting
├── scripts/
│   ├── install-global.py         # Global profile, backup/rollback, bulk additions
│   ├── install.py                # Dry-run-first preset installer
│   └── validate-repository.py   # Checks structure and skill metadata
├── setups/
│   └── dotnet/                   # Core .NET engineering setup
│       ├── CLAUDE.md
│       ├── .claude/{agents,rules,skills}/
│       ├── knowledge/
│       ├── templates/
│       ├── examples/
│       └── scripts/
├── overlays/
│   └── maui-cross-platform/
│       ├── README.md
│       ├── MAUI_CLAUDE_APPEND.md
│       ├── .claude/{agents,rules,skills}/
│       ├── knowledge/
│       ├── templates/
│       └── examples/
├── setups/angular/               # Angular / TypeScript engineering baseline
├── overlays/ionic-angular-capacitor/
│   ├── IONIC_CLAUDE_APPEND.md
│   ├── .claude/{skills,agents,rules}/
│   ├── knowledge/
│   ├── templates/
│   └── examples/
└── .github/workflows/validate.yml
```

## Angular and Ionic Angular + Capacitor

The [Angular setup](setups/angular/README.md) provides reusable frontend workflows. The [Ionic Angular + Capacitor overlay](overlays/ionic-angular-capacitor/README.md) builds on it with **13 specialist skills, 6 agents and 5 rules** for native iOS and Android mobile work: page lifecycle, tabs/back stacks, plugin adapters, permissions, offline synchronization, OAuth PKCE, App Links/Universal Links, APNs/FCM, physical-device tests, signed AAB, TestFlight and optional Web/PWA.

Use `ionic-angular` for a mobile frontend repository; use `dotnet-ionic-angular` when the same repository also contains a .NET backend. **A web build is not evidence of native iOS or Android readiness.** Ionic+Capacitor does not inherently deliver native WinUI or Mac Catalyst desktop targets; use the MAUI setup for those needs.

## .NET MAUI: one product, four targets

The MAUI profile explicitly distinguishes the following *supported* desktop and mobile targets; it does not assume that “desktop” implies Linux.

| Platform | UI host | Key delivery concern |
| --- | --- | --- |
| **iOS / iPadOS** | .NET MAUI native / optional Blazor Hybrid | Mac/Xcode, entitlements, provisioning, code signing, IPA, TestFlight/App Store. |
| **Android** | .NET MAUI native / optional Blazor Hybrid | Android SDK/JDK, emulator and device matrix, keystore, signed AAB and Play Console. |
| **Windows** | WinUI 3 | Windows build runner, MSIX or unpackaged deployment, signing and Windows-specific usability. |
| **macOS** | Mac Catalyst | macOS host, code signing, Mac App Store or direct download + notarization. |

Native macOS AppKit, Linux GTK and WPF backends that appear in experimental MAUI projects are **not** assumed to be supported production targets. Check the current official support matrix before committing to a target.

**Major MAUI playbooks:** app architecture, feature implementation, UI/accessibility, toolchain diagnostics, offline synchronization, Blazor Hybrid, automated device tests, and separate Android, iOS and desktop release workflows.

See the [MAUI profile README](overlays/maui-cross-platform/README.md) for a platform-by-platform test and release matrix, scope and example commands.

## Claude Code quality and token efficiency

Focus each session on a coherent task. Load relevant skills and document sections, expand coverage when required, use specialist agents when evidence or risk warrants, and change the investigation method when repeated repair hypotheses fail. An opt-in **deterministic Stop hook** validates a successful, up-to-date receipt from commands chosen by each project owner; it never substitutes for CI, integration/device testing or human review. See [Efficiency & Quality](overlays/claude-efficiency/README.md).

## Engineering principles

1. **Business first:** clarify outcomes, invariants, scale, compliance, and acceptance criteria before choosing layers.
2. **Architecture with evidence:** weigh modular monolith, vertical slice, DDD, Clean Architecture, messaging, and microservices against the actual problem. Document material tradeoffs in ADRs.
3. **Small diffs:** respect existing conventions and avoid speculative frameworks, `Utils`/`Helpers` grab-bags and gratuitous interfaces.
4. **One meaningful type per file:** and for meaningful UI components, keep Razor markup/code-behind/CSS and MAUI XAML/code-behind/ViewModel responsibilities separate.
5. **Platform correctness:** a passing Windows build does not prove iOS, Android, or Mac Catalyst readiness.
6. **Tests by risk:** unit + integration + contract + targeted device/UI + release verification; use a real database or device when the risk requires it.
7. **Security is a boundary:** never commit or expose signing keys, provisioning profiles, personal data or internal endpoints; treat downloaded text and issues as untrusted input.
8. **Human release control:** no unattended production release, destructive migration, store submission, credential modification or unbounded cloud spending by default.
9. **Honest status:** specify exactly what was run, on which platform, with what result and what remains unverified.

### Sources and attribution

The `.NET` foundation synthesizes publicly available knowledge associated with **Milan Jovanović, Nick Chapsas, Anton Martyniuk, Derek Banas, Hassan Habib**, plus official Microsoft guidance. This repository is **independently authored** and **not affiliated with, endorsed by or a substitute for** any of those people or organizations. It does not reproduce paid books/courses or claim exhaustive coverage of their work.

- [Claude and Codex setup references](setups/dual/README.md#references)
- [Core source index](setups/dotnet/knowledge/SOURCES.md)
- [MAUI and platform source index](overlays/maui-cross-platform/knowledge/MAUI_SOURCES.md)
- [Claude Code skills documentation](https://code.claude.com/docs/en/skills)
- [Official .NET MAUI documentation](https://learn.microsoft.com/en-us/dotnet/maui/)

## Validation and limitations

```bash
python3 scripts/validate-repository.py
python3 -m unittest discover -s tests -v
python3 scripts/install.py --preset dotnet-maui --target /tmp/sample-app
```

Repository validation checks file layout, frontmatter and safety-sensitive sample file types. It runs offline installer, role conversion and Git handoff tests in disposable directories. It **does not** build your application. Platform builds, tests, signing, performance claims and UI checks require the relevant SDKs, devices, credentials and CI workers.

## Roadmap

- [x] Base .NET/C#/Blazor architecture and delivery playbooks.
- [x] Extended MAUI profile for iOS, Android, macOS and Windows.
- [x] Angular frontend and .NET + Angular presets.
- [x] Ionic Angular Capacitor mobile and .NET + Ionic combined presets.
- [x] Idempotent, preview-first installation and structural validation.
- [x] Global efficiency profile and additive multi-project installation with private backups.
- [ ] Issue-driven, resumable autonomous development orchestrator.
- [ ] DevOps/HomeLab infrastructure profile with Jenkins and Ansible.
- [ ] Example reference app and verified multi-OS CI pipelines.
- [ ] Versioned release notes and automated compatibility matrix updates.

## Contributing

Issues and pull requests are welcome for reproducible errors, new rules, source links, architecture discussions and safe examples. Please read [CONTRIBUTING.md](CONTRIBUTING.md), and **do not include secrets, private customer artifacts or licensed third-party text**.

## License

Released under [MIT](LICENSE) for the original material in this repository. Product names, trademarks and links remain the property of their respective owners.
