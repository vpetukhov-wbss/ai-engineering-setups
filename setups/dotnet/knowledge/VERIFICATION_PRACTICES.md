# Evidence for engineering decisions

Open the section for the current risk. The cases use synthetic data. Replace policies, thresholds, fixtures and commands with the repository's own. Record the revision, environment, observation and any gap that would change the decision.

## Review boundaries

For a pull request, record the base ref's commit and the proposed head from the same PR snapshot. Use the actual target branch. A local checkout might contain a synthetic merge commit, a stale branch or unrelated edits. The following Bash examples assume both variables contain confirmed full commit IDs available locally.

```bash
git merge-base --all "$BASE_SHA" "$HEAD_SHA"
git diff --stat "$BASE_SHA...$HEAD_SHA"
git diff --check "$BASE_SHA...$HEAD_SHA"
git diff --no-ext-diff --no-textconv "$BASE_SHA...$HEAD_SHA" -- src/Stock.cs
git show "${HEAD_SHA}:src/Stock.cs"
```

Check the merge-base result before continuing. With one common base, the three-dot diff shows what changed on the proposed side since divergence. Inspect each relevant path, including tests and build definitions. The last two commands illustrate one path. For a deletion inspect the prior file at the common base. A whitespace failure is a separate observation from a behavioral defect. If the merge base is absent, ambiguous or the provider truncated a patch, obtain the complete comparison for the pinned revisions or identify the exact gap. A passing PR diff review leaves integration with newer target changes to the merge-result checks.

For one ordinary commit, compare the commit to its parent. For a merge, name the parent in scope. To assess the effect on the first parent use `git diff "${COMMIT_SHA}^1" "$COMMIT_SHA"`. For a root commit use `git show "$COMMIT_SHA"`.

A local file may appear in several views simultaneously. For example, a pending commit removes an ownership check, a later unstaged edit restores it and a new test remains untracked. Comparing only the final file to HEAD hides the staged regression.

| View | Read-only inspection | What to verify |
| --- | --- | --- |
| Index | `git diff --cached` and `git show :src/Stock.cs` | What a commit of the index would contain |
| Working tree | `git diff` and actual source | What remains outside the index |
| New files | `git ls-files --others --exclude-standard` | Which permitted new files are needed for the build or behavior |

A run against the combined working tree cannot prove that the staged version builds. Keep test results attached to the version actually exercised. Respect repository deny rules for every view.

## Authorization matrix

Example policy for a fictional order service. A clerk may cancel only their own pending orders in their active company. A manager can cancel any pending order in that company. Revocation takes effect on the next request. The service conceals inaccessible resources and reports state conflicts only after authorization. Derive these choices from the real policy in an actual review.

| Principal | Action | Owner | Tenant | State | Expected observation |
| --- | --- | --- | --- | --- | --- |
| Clerk | Cancel | Self | A | Pending | Accepted, exactly one cancellation effect |
| Clerk | Cancel | Peer | A | Pending | Denied, no order detail |
| Manager | Cancel | Peer | A | Pending | Accepted, exactly one cancellation effect |
| Manager in A | Cancel | Peer | B | Pending | Denied, no order detail |
| Revoked manager | Cancel | Peer | A | Pending | Denied despite earlier UI access |
| Manager | Cancel | Peer | A | In production | Conflict, state unchanged |
| Anonymous | Cancel | Any | A | Pending | Authentication challenge under the API contract |

Trace the effective principal, tenant resolution, scoped lookup, operation-specific authorization and state guard. Confirm that background handlers, caches and queued work preserve the same boundaries where required. For mutable ownership, examine what happens if the owner changes after the authorization decision but before the write.

For an isolated HTTP test use a new fixture for each row and identities created only for that fixture. Exercise the real authorization policy. Test authentication substitutes can establish identities but leave token validation unverified. Pair denial with success for an eligible actor so a broken route cannot make every negative test appear green. Compare persisted order state and durable business events before and after each denied operation. Check the response contract and diagnostic data for private details, allowing the project's required denial audit.

If only code is available, cite the decision point and missing path. Label each proposed test as unrun. Do not exercise a live service to fill an evidence gap.

## Competing transitions

Suppose an order can move from pending to either cancelled or in production. A unit test can verify allowed transitions. Proving that concurrent writers cannot both succeed requires the actual persistence mechanism.

1. Create a uniquely scoped pending order in a disposable instance of the production database engine. Commit the seed so both operations can see it. Use independent service scopes, connections and EF contexts.
2. For optimistic writes, pause both operations after reading the same state and before saving. For a single conditional update, synchronize just before dispatch and cover both serial orderings separately. Do not require a second participant to reach a barrier while waiting on a lock already held by the first.
3. Release the two writers. Use a bounded timeout, observe both tasks, and classify the actual conflict outcome. A timeout, deadlock or infrastructure exception cannot count as a valid loser.
4. From a third context check that exactly one transition persisted, its state matches the successful command and only its required event exists. Verify a separate tenant's control row is unchanged. Clean up after both operations stop.

Example C# assertions for an xUnit fixture where the service maps expected contention to a typed conflict. The names are illustrative. Adapt them to the project's actual result type and event contract.

```csharp
var outcomes = await Task.WhenAll(cancelTask, startTask);
var winner = Assert.Single(outcomes.Where(x => x.Kind == Outcome.Accepted));
Assert.Single(outcomes.Where(x => x.Kind == Outcome.Conflict));

await using var verification = await contextFactory.CreateDbContextAsync(ct);
var order = await verification.Orders
    .SingleAsync(o => o.TenantId == tenantId && o.Id == orderId, ct);
Assert.Equal(winner.ExpectedState, order.State);
var events = await verification.Outbox
    .Where(e => e.TenantId == tenantId && e.OrderId == orderId)
    .ToListAsync(ct);
Assert.Equal(winner.OperationId, Assert.Single(events).OperationId);
```

This fixture starts with no events for the order and retains the outbox record during verification. If the contract permits audit events, isolate the mutually exclusive business effects before counting. A stored outbox row only demonstrates durable intent. Confirm broker delivery and consumer deduplication separately where required.

**Check whether the test is sensitive.** In an authorized disposable test variant, omit the pending-state guard from the conditional update when it is the only protection. The conflicting transition should now be detected. If another constraint still prevents the mutation, identify that protection. Never weaken controls in shared code for this exercise.

**Check whether the test ran.** Discover the actual test project, target framework, runner and test name. With an existing VSTest project, a Bash example is `dotnet test "$TEST_PROJECT" --filter "FullyQualifiedName~OrderTransitionTests"`. Confirm that the intended test appears in the run result and reached its assertions. If no tests match, check discovery without the filter, runner-specific syntax, adapter and configuration. Separate skipped platform tests from passes.

## Recovery evidence

During a fulfillment incident keep a timeline of deployment, symptoms, mitigation and measurements. Name the affected workflow, responder and next update. Use privacy-safe operation IDs in a restricted environment. Summarize counts and failed stages in reports.

| Observation | Explanation to test | Evidence against it |
| --- | --- | --- |
| API responses recover but oldest pending age rises | Worker stopped consuming | Successful completions for the affected partition continue |
| Completions continue below intake | Processing capacity too low | The same backlog grows while completed unique orders exceed new admissions and no retries or transfers account for growth |
| Retries rise after a provider timeout | Provider accepted before the caller timed out | Authoritative provider records establish rejection for the same operation |

Example five-minute window. Start with 60 pending orders, accept 120 unique orders and complete 90. With no cancellations or transfers, expect 90 pending. If the dashboard shows only 50, reconcile the other 40 against durable states and dead-letter records before claiming recovery. Distinguish queue deliveries from unique order IDs. Retries can inflate throughput while no additional customer orders complete.

Report containment, recovery and root cause independently. A restart followed by a quiet interval leaves the cause unknown. Verify the affected cohorts complete within objectives for an agreed interval, backlog drains and historical outcomes are reconciled. For uncertain external effects, verify the operation ledger before proposing a replay. Assign a separate owner and validation plan for any repair.

## Rollout gates

Use service-specific objectives and an existing release owner. The following numbers illustrate one team's policy and have no default authority. The team requires a 20-minute window and 500 representative order requests per wave, an error rate at most 1%, p95 at most 300 ms, healthy completion lag and zero duplicate orders. Compare with the stable cohort over the same interval and break down results by affected operation. Compare absolute objectives as well as relative changes.

| Canary observation | Decision | Next check |
| --- | --- | --- |
| No requests in 20 minutes | Hold | Verify routing and measurement. Gather representative traffic or an approved substitute |
| 8 failed requests out of 500 | Stop at 1.6% | Check failures by cohort, contain and use the rehearsed recovery plan |
| 1 error in 500, p95 250 ms, one duplicate | Stop | Prevent further duplicate effects and reconcile affected operations |
| Traffic, latency, errors, lag and correctness all meet policy | Eligible for the next wave only | Confirm the owner decision and repeat monitoring |

Test compatibility before reversal. For a new stored field or event, first expand the schema and deploy readers that tolerate old and new representations. Rehearse both versions against existing records, records written by the new writer and pending messages. A tested fallback must read every representation present after cutover. If the old release cannot, keep the new write path disabled until a compatible fallback or tested forward recovery exists. Retire old data only after the rollback horizon and consumer migration.

Validate recovery with a disposable restore. Time the entire operation through application readiness, compare the most recent restored business record with the recovery point objective and exercise one representative transaction. Record the backup identifier, restore time, loss window, integrity checks and operator. The existence of a backup alone leaves recovery unverified.

## Further reading

Reviewed 2027-01-01. Verify tooling against the target repository's pinned SDK and runner.

- [Git comparisons and working tree modes](https://git-scm.com/docs/git-diff)
- [ASP.NET Core resource authorization](https://learn.microsoft.com/en-us/aspnet/core/security/authorization/resource-based?view=aspnetcore-10.0) and [HTTP integration tests](https://learn.microsoft.com/en-us/aspnet/core/test/integration-tests?view=aspnetcore-10.0)
- [EF Core testing strategy](https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy) and [VSTest filters](https://learn.microsoft.com/en-us/dotnet/core/testing/selective-unit-tests)
- [Google SRE incident management](https://sre.google/sre-book/managing-incidents/)
- [Azure Well-Architected safe deployments](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments)
