---
name: api-contracts
description: "Review REST and OpenAPI changes against released consumers, authorization, error semantics, pagination and retries."
---

# API contract compatibility

## Workflow

1. Identify operation, actor, tenant, command or projection, exposed data and supported consumers. Pin the released contract from a versioned OpenAPI document, SDK, captured sanitized fixture or consumer test. Record any missing baseline.
2. Follow the route through binding, validation, authorization, handler, serializer and error mapping. Compare actual behavior to the published contract in both directions. Check operation-level policies in `knowledge/API_SECURITY.md`.
3. For changed payloads use **Released consumer** in `knowledge/DATA_OPERATIONS.md`. Review only unless edits were requested.

## Decisions

- **Shape.** Check verb, resource identity, media type, headers, field names, required vs optional, omitted vs null, enum handling, precision and defaults. An extra field may be safe for tolerant readers. Verify strict and generated clients before declaring compatibility.
- **Meaning.** Check currency, units, time zones, sort stability, status codes and side effects even with an empty schema diff. Bound filters and page sizes, whitelist sort fields, add a unique tie-breaker and bind cursors to their query and tenant.
- **Retries.** Specify validation and stable ProblemDetails codes without internal errors. Distinguish stale preconditions, conflicts, quota limits and unknown outcomes. For retryable commands define principal/tenant scope, key retention, payload mismatch, in-progress response and replay semantics. Enforce authorization again on replay.
- **Transition.** Preserve the old representation when feasible. For incompatible changes use the repository's versioning policy, document dual support, migration owner, consumer adoption signal, retirement condition and rollback.

## Example

A mobile client expects `total` in EUR. Returning only `totalEur` can throw or silently produce zero. Keeping the original field but sending 1250 cents for 12.50 EUR also breaks it. Preserve the old value and unit. Add the new representation only where supported.

## Verification

Replay the released client's request against a candidate test server and parse the result using its old settings. Assert values, units and status. Include invalid input, unauthorized and cross-tenant access, stale update, repeat request and pagination ties where relevant. Check OpenAPI success and error examples against fixtures.

## Output

Report baseline, affected clients, structural and behavioral differences, compatibility verdict per client, test evidence, unverified consumers and rollout actions. Never infer compatibility from a schema diff alone.
