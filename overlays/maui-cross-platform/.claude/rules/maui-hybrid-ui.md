---
paths:
  - "**/*BlazorWebView*"
  - "**/MauiProgram.cs"
  - "**/MainPage.xaml"
  - "**/*Hybrid*/**/*.razor*"
  - "**/*Maui*/**/*.razor*"
  - "**/*MAUI*/**/*.razor*"
  - "**/*Mobile*/**/*.razor*"
---

# Blazor Hybrid host

- Confirm that a MAUI BlazorWebView actually consumes the component or host change before applying Hybrid guidance. For a shared component identify both hosts. Use `.claude/skills/maui-blazor-hybrid/SKILL.md` for the native rendering and integration path.
- Keep markup, substantial partial class logic and scoped styles separate. Expose only required native capabilities through narrow DI services. Validate external navigation. Use secure system authentication and keep credentials out of URL parameters and page state.
- Check WebView initialization, disposal and resume without duplicate callbacks. Test Back, keyboard, focus, safe areas and touch on the target runtime. Allow platform-specific UX where shared markup would harm accessibility.
- Verify representative Release builds with the configured trimming or AOT settings. Record missing platform evidence explicitly.
