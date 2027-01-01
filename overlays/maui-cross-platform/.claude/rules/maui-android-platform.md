---
paths:
  - "**/Platforms/Android/**"
  - "**/*Android*.cs"
  - "**/AndroidManifest.xml"
---

# Android behavior and delivery

- Confirm the MAUI Android target, minimum and target API levels, SDK and JDK against the project and current publication requirements. Inspect the merged manifest for exported components and unnecessary permissions.
- Request sensitive capabilities only when used. Verify refusal, revocation, notification behavior, scoped storage and battery limits. Protect private files and keep keystore material out of source, logs and chat.
- Exercise system Back, activity recreation, process death and cold or warm deep links. Validate destinations and require the current account's authorization before loading data.
- For release evidence follow `.claude/skills/maui-android-release/SKILL.md`. Identify the signed AAB, build, tested device and CI run. Obtain explicit approval even for an internal track upload.
