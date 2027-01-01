---
paths:
  - "**/Platforms/Windows/**"
  - "**/Package.appxmanifest"
  - "**/Platforms/MacCatalyst/**"
---

# Desktop MAUI

- Identify Windows WinUI or Mac Catalyst, supported versions and runtime identifiers. Verify supported targets against the installed workload before promising any additional OS support.
- Test keyboard traversal and shortcuts, pointer input, accessible focus, high DPI and window resizing. Verify independent state across windows, file activation and cleanup when one window closes.
- For packaging use `.claude/skills/maui-desktop-release/SKILL.md`. Choose MSIX or unpackaged behavior on Windows and App Store or approved notarized distribution on Mac. Validate identity, install, upgrade, data retention and uninstall on each applicable OS.
- Provide separate build and package evidence per desktop platform. Phone tests cannot establish desktop readiness. Require explicit approval for external distribution.
