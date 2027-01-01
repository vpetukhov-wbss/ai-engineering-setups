---
name: maui-mobile
description: "Build or review .NET MAUI mobile workflows, MVVM, native or Hybrid UI, account-safe offline behavior and device validation."
---

# Scope a .NET MAUI change

## Workflow

1. Inspect target frameworks, workloads, host OS, pinned SDK, Android SDK/JDK or Xcode availability, and signing prerequisites. State which targets can be exercised here.
2. Inspect installed skills. If present, use only the relevant procedure below. The base setup can use `knowledge/MAUI.md` directly without an overlay.

| Task | Optional procedure |
| --- | --- |
| Host or build failure | `/maui-toolchain-check` |
| Architecture, feature, Hybrid or accessibility | `/maui-app-architecture`, `/maui-feature`, `/maui-blazor-hybrid` or `/maui-ui-quality` |
| Queued writes or conflicts | `/maui-offline-sync` |
| Device evidence | `/maui-device-test` |
| Distribution | `/maui-android-release`, `/maui-ios-release` or `/maui-desktop-release` |

## Decisions

- Preserve the host. Weigh native controls and device access against Razor reuse. Keep XAML and code-behind thin. For stateful workflows use a ViewModel, typed bindings, explicit DI lifetimes and narrow platform adapters. Cancel stale navigation work, prevent duplicate taps and dispatch UI updates on the UI thread.
- Authenticate in the system browser. Protect tokens in secure storage. Keep credentials out of WebView content, binaries and logs. Validate deep links and request permissions at point of use.
- Distinguish stale reads from durable queued writes. Define retention, conflict and retry policy. Read **Account changes** in `knowledge/APPLICATION_DECISIONS.md` when work survives a session.

## Example

A saves an offline order. The process dies. B signs in and connectivity returns. A's pending order must remain invisible and unsent under B. Resume only under its authorized owner or apply the agreed purge policy.

## Verification

Test ViewModel transitions, process restart, revocation, slow connections, dark mode and accessibility. Verify signing, provisioning, store disclosures, trimming and Release on each applicable platform separately. Publish only with explicit approval.

## Output

For each OS record configuration, build, emulator or simulator, physical device, commands, results and blockers. Android Debug success leaves iOS Release unverified.
