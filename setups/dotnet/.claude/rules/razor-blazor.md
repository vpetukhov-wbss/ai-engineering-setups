---
paths:
  - "**/*.razor"
  - "**/*.razor.cs"
  - "**/*.razor.css"
  - "**/*.razor.js"
  - "**/*.cshtml"
  - "**/*.cshtml.cs"
  - "**/*.cshtml.css"
---

# Razor and Blazor

- Identify Razor Pages, MVC, Blazor web or Hybrid from the actual host. For Blazor changes use `.claude/skills/blazor-ui/SKILL.md`. For a component shared with a native WebView also check `.claude/skills/maui-mobile/SKILL.md` in its native host.
- Keep markup, substantial component logic and scoped styles in .razor, .razor.cs and .razor.css files. Preserve PageModel conventions for Razor Pages. Validate inputs and enforce resource access on the server. Hiding controls cannot grant or deny access.
- Match web render mode to required interaction, latency, trust and SEO. Keep prerender repeatable. Initialize browser-only JS after interactive render and release subscriptions, timers and JS handles on disposal.
- Guard stale async completions and render loops. Use stable keys for changing lists and measure before virtualizing. Verify loading, error, empty and reconnect states where applicable, plus labels, keyboard navigation and focus.
