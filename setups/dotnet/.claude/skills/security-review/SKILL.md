---
name: security-review
description: "Review .NET, Blazor and MAUI authorization, tenant isolation, secrets, trust boundaries and abuse controls."
---

# Review access and data handling

## Workflow

1. Work read-only unless fixes are explicitly requested. Map affected assets, data classification and residency, principals, entry points and trust boundaries. Follow one critical request or message through storage, logs and downstream effects.
2. Derive a matrix of **role × action × owner × tenant × resource state** from the policy. For each distinct outcome locate the server-side decision and data scope. Record missing policy decisions explicitly.
3. Separate identity validation (issuer, audience, lifetime, session) from current permission and resource checks. Trace trusted tenant selection, revocation behavior, background identities and cache partitioning. Check the write still enforces mutable conditions at commit.
4. For relevant boundaries consult `knowledge/API_SECURITY.md`. Review encoding including Blazor MarkupString, query parameterization, outbound destinations, upload restrictions, payload limits, rate limits and enumeration. Check secret storage, cloud and CI privilege, dependency scan results and redaction.

## Decisions

- Client checks in Blazor or MAUI guide the UI. A hidden button leaves server enforcement unverified. For cookie-based writes check antiforgery separately from CORS and authentication.
- Use the documented denial and disclosure policy. A forbidden operation and an invalid business transition can have different outcomes. Keep private resource details out of both.
- Never open, reproduce or transmit credentials. If evidence indicates exposure, report the location privately without values and recommend immediate revocation or rotation by the owner.

## Example

A staff member can cancel a pending order only in their company. Compare an allowed cancellation with the same role in a second company and with a revoked grant. After denial expect no protected fields, order changes or business events. A separate sanitized denial audit may be required.

## Verification

Use **Authorization matrix** in `knowledge/VERIFICATION_PRACTICES.md` for fixture design. Run only permitted isolated tests with synthetic identities and data. Avoid live requests. With Read, Grep and Glob alone, report static evidence and mark runtime behavior unverified. Inspect response, persisted state and queued effects independently.

## Output

Return the matrix, policy source, file and line, evidence type (code, observed test, proposed test), impact, priority, smallest control, regression check and residual risk. Identify unreviewed boundaries and avoid claiming end-to-end protection from a partial check.
