---
paths:
  - "**/*.csproj"
  - "**/*.props"
  - "**/*.targets"
  - "**/.github/workflows/**"
  - "**/azure-pipelines*.yml"
  - "**/azure-pipelines*.yaml"
---

# MAUI build and release checks

- Confirm this change affects a MAUI target or runner first. For build failures consult `.claude/skills/maui-toolchain-check/SKILL.md` with the actual TFMs, SDK, workloads and host. Check Android SDK/JDK, Apple Mac/Xcode or Windows SDK/WinUI as applicable.
- Keep untrusted PR jobs isolated from signing identities, service credentials and upload permissions. Use protected jobs with explicit approval. Keep private keys, profiles, keystores and sensitive artifacts out of source and logs.
- For device coverage use `.claude/skills/maui-device-test/SKILL.md`. Separate pure .NET tests, platform builds, signed packages, installation, upgrades and store acceptance. Record the actual artifact and OS for each result.
- Exercise logout and local data, offline reconciliation, push, deep links, denied permissions, background transitions and accessibility. An unavailable target stays unverified.
