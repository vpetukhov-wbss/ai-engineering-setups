---
paths:
  - "**/*.xaml"
  - "**/*.xaml.cs"
  - "**/*ViewModel.cs"
  - "**/ViewModels/**/*.cs"
  - "**/MauiProgram.cs"
---

# XAML and MVVM

- Confirm a MAUI project. For a screen or command change use `.claude/skills/maui-feature/SKILL.md`. Keep XAML for structure, code-behind for view glue, ViewModel for state and services for business I/O. Prefer existing compatible MVVM generators over introducing another framework.
- Set the appropriate `x:DataType` on bound views and data templates. Correct mismatches instead of silencing binding checks. Verify behavior after template reuse and navigation.
- Choose page, ViewModel and service lifetimes deliberately. Keep tenant and account state out of mutable globals. Dispose handlers and subscriptions. Dispatch UI updates to the main thread.
- Exercise double taps, cancellation, stale completions and retry after failure. Verify feedback, keyboard and screen reader access, reduced motion and responsive layouts. Distinguish device observations from code inspection.
