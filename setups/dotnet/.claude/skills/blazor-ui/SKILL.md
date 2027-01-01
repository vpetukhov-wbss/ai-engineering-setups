---
name: blazor-ui
description: "Build or review Razor and Blazor UI for render modes, async state, accessible forms, authorization and browser behavior."
---

# Build a Razor or Blazor screen

## Workflow

1. Identify Razor Pages, MVC or Blazor, the pinned version, host, per-component render mode, prerendering, authentication and design system. Follow the relevant conventions in `knowledge/RAZOR_BLAZOR.md`.
2. Name the capability. For substantial components use `.razor` for markup, `.razor.cs` for a partial class and `.razor.css` for isolated styles. Keep business policy in the application or domain.
3. Assign each state value to the URL, component, parent or user-scoped service. Specify loading, empty, ready, stale, error and submitting states. Leave valid markup before each incomplete await. Cancel superseded work and guard all late results, errors and busy flags against replacement or disposal.
4. Use semantic controls, labels, accessible errors, focus recovery and keyboard navigation. Block duplicate submissions, validate on both sides and enforce authorization on the server independently of `AuthorizeView`.

## Decisions

- Static SSR can serve content and ordinary form posts. Use interactive behavior where needed. Allow prerender and interactive initialization to repeat safely. Run DOM interop after interactive render, guard one-time setup and release subscriptions, timers and JS resources.
- Use stable `@key` values where identity matters. Consider pagination or virtualization for measured list costs. Avoid a circuit-long shared DbContext.
- For parameter or locale changes, read **Latest selection wins** in `knowledge/APPLICATION_DECISIONS.md`. Cancellation alone cannot order responses.

## Example

A Bulgarian request stalls. The user selects English without reloading. Complete English first, then let Bulgarian succeed or fail despite cancellation. Both the text and selector must remain English with no stale error.

## Verification

Use controllable component requests to reverse completion order and dispose mid-load. Test protected operations through the server. In a browser check responsive layout, focus, refresh and JS initialization count. Exercise disconnect and reconnect for Interactive Server. For a static page test rendered content, links, forms and accessibility.

## Output

Identify the state owner, mode, evidence by test layer, unverified states and smallest corrective change.
