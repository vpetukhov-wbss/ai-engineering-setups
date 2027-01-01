---
paths:
  - "**/*.cs"
  - "**/*.csproj"
  - "**/*.props"
  - "**/*.targets"
  - "**/*.sln"
  - "**/*.slnx"
  - "**/*.slnf"
  - "**/global.json"
---

# C# and .NET changes

- Check the owning project, SDK, target frameworks, LangVersion and imported MSBuild files. For shared package or build changes, identify affected consumers, conditional targets and restore/build coverage. Preserve version pins unless an upgrade is in scope.
- Follow project analyzers and nullable policy. Prefer file-scoped namespaces, one public domain or application type per file and clear access modifiers. Use records for value semantics, constructors to enforce invariants and sealing only with intent.
- Validate input at the boundary, enforce business rules at state changes and map expected failures to stable API errors. Keep constructor dependencies explicit. Never capture scoped state in a singleton.
- For a feature follow `.claude/skills/dotnet-feature/SKILL.md`. Cover failure and success paths. Measure before adding pooling or low-level optimizations.
- Keep I/O asynchronous with owned tasks and a clear cancellation boundary. If any file introduces cross-instance coordination, startup seeding or duplicate external effects, consult `.claude/rules/dotnet-distributed-locking.md` regardless of the filename.
