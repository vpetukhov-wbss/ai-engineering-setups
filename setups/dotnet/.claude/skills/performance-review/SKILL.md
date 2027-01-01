---
name: performance-review
description: "Diagnose .NET, EF Core, Blazor or MAUI latency, throughput and resource regressions with reproducible measurements."
---

# Performance investigation

## Workflow

1. Define the user-visible operation, workload distribution, SLO, acceptable regressions and rollback trigger. Record baseline and candidate revisions, runtime, build mode, hardware, dependencies, data size/skew, offered rate, client concurrency, warm-up, sample duration and repetitions.
2. Separate cold starts from steady state. Compare equivalent runs and repeat to estimate variability. If conditions differ, describe the mismatch and propose a controlled rerun.
3. Use **RED** (rate, errors, duration) and **USE** (utilization, saturation, errors) from `knowledge/PERFORMANCE_OBSERVABILITY.md`. For interpreting tail latency see **Comparable load** in `knowledge/DATA_OPERATIONS.md`.

## Decisions

- Trace the critical path across queue, HTTP, SQL, serialization, network and rendering. Check generator saturation, ThreadPool starvation, synchronous blocking, connection pools, retries and queue age before tuning concurrency.
- For database time inspect query counts, generated SQL, plans, index use, projections, pagination, locks and logical reads. For CPU or memory pressure use profiles and allocation/GC evidence. A BenchmarkDotNet result applies to the measured code path only.
- For Blazor inspect render frequency, component count, virtualization and JS interop. For MAUI measure launch, frames, layout and image allocations on comparable physical devices.
- Change one proven bottleneck per experiment. Avoid speculative pooling, Span conversions or caches. For caching include freshness, tenant isolation, hit ratio, stampede risk and failure behavior.

## Example

At equal offered load, successful-request p95 falls from 800 to 500 ms while timeouts rise from 0.1% to 8%. Slow requests may have left the sample. Compare total attempts, successful operations per second, errors and deadline compliance before recommending release.

## Verification

Use an isolated, approved workload. Keep timeouts, warm-up and client behavior fixed. Report p50/p95/p99 with sample counts and population definitions alongside failures, resource peaks and run-to-run spread. Recheck correctness and degraded dependencies. Faster computation in one function needs end-to-end confirmation before predicting faster checkout.

## Output

Provide a comparable baseline/candidate table, trace or profile evidence, limits of inference, up to three prioritized experiments and rollback criteria. If execution is unavailable, supply the measurement plan and leave speedup unclaimed.
