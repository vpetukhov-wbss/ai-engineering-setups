---
paths:
  - "**/Platforms/iOS/**"
  - "**/Platforms/MacCatalyst/**"
  - "**/Info.plist"
  - "**/Entitlements.plist"
  - "**/PrivacyInfo.xcprivacy"
---

# Apple platform integration

- Confirm the iOS, iPadOS or Mac Catalyst target and compatible Mac, Xcode and workload. Match the bundle ID, entitlements, signing capability and provisioning profile without opening credential files.
- Trace each capability to its usage text, privacy declarations and actual behavior. Test permission refusal, APNs routing and authorized universal links after both cold launch and resume. Persist pending work before suspension and recover from interrupted background execution.
- Check keyboard, pointer, windows and file selection separately on Mac Catalyst. For iOS or iPadOS delivery consult `.claude/skills/maui-ios-release/SKILL.md`. For Catalyst delivery consult `.claude/skills/maui-desktop-release/SKILL.md`.
- Treat signing and provisioning material as protected assets. Require explicit human approval for uploads, publication and notarization.
