---
paths:
  - "**/*.xaml"
  - "**/*.xaml.cs"
  - "**/*ViewModel.cs"
  - "**/ViewModels/**/*.cs"
  - "**/MauiProgram.cs"
  - "**/Platforms/**"
---

# MAUI workflows

- Confirm the owning project uses MAUI before applying mobile guidance to XAML or a ViewModel. For device behavior and native or Hybrid features follow `.claude/skills/maui-mobile/SKILL.md`. Check which platform procedures are installed.
- Use thin pages, typed bindings and a ViewModel for stateful screens. Choose DI lifetimes explicitly. Guard double submissions, cancel obsolete navigation work and marshal UI updates to the main thread.
- Put native access behind narrow interfaces. Request permissions in context and handle denial. Keep credentials out of binaries and logs. Use secure storage and isolate offline state by tenant and account.
- Exercise process death, resume, deep links, offline replay, account switch and orientation changes. Report each platform and configuration separately. Require human approval for changes to signing, app identity, entitlements and distribution.
