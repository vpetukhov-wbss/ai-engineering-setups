# Application decisions in practice

Read the section named by the active skill. Examples use invented policies and illustrative C# fragments. Check the project's runtime, contracts, provider and policy before applying them.

## Competing transitions

Suppose an accepted order can either be cancelled by its buyer or started by production. Assume both actors are authorized within the order's tenant. Confirm any priority rule with the business owner.

| Rule and owner | Given | When | Then | Forbidden effect | Observation |
| --- | --- | --- | --- | --- | --- |
| C1 · Orders | Accepted, owned by buyer | Buyer cancels | Cancelled | Production starts | Reload order and inspect production requests |
| P1 · Orders | Accepted, assigned to plant | Operator starts | In production | Cancellation succeeds afterward | Reload and try cancellation |
| C2 · Orders | Accepted, unrelated buyer | Other buyer cancels | Access denied under the API's disclosure policy | State or events change | Compare state, version and event count |
| R1 · Orders | Same accepted version | Both actions race | One legal transition if both are valid and storage succeeds | Both effects occur | Compare both responses and persisted effects |

A domain function describes legal moves. Perform authorization before using the result.

```csharp
static OrderState? Next(OrderState current, OrderAction action) =>
    (current, action) switch
    {
        (OrderState.Accepted, OrderAction.Cancel) => OrderState.Cancelled,
        (OrderState.Accepted, OrderAction.Start) => OrderState.InProduction,
        _ => null
    };
```

A state check in memory cannot serialize two requests. Include the tenant, identity, expected state and version in the write guard or use equivalent provider concurrency support. Apply the transition and any required durable effect in one transaction. When no row changes, establish the outcome without revealing another tenant's record. First successful write wins only where the business accepts that policy. A requirement to prioritize cancellation needs a definition of ordering and an authoritative sequencer.

Test with two independent contexts reading the same version. Pause both after the read, release them together and inspect committed state from a third context. Exercise each serial order too. Sleeps cannot guarantee the intended interleaving.

## Commit outcomes

For a retriable CreateOrder request, the API authenticates and authorizes, the domain validates lines and totals, and the database enforces uniqueness of the operation within its ownership scope. A sender owns any required external delivery. Assign a stable operation ID before retrying. Store its request fingerprint and logical result under a unique key scoped to tenant, authorized caller and operation type. Define normalization, retention and payload mismatch behavior in the contract.

| Observation | Action | Proof |
| --- | --- | --- |
| Request cancelled before mutation | Stop and release resources | No order, successful receipt or dispatch obligation |
| Commit confirmed, HTTP response lost | Reauthorize and read the matching receipt on retry | Same order identifier and one local obligation |
| Connection lost during commit | Reconcile against authoritative storage with a fresh context and a bounded independent deadline | Preserve an unknown outcome if unresolved. Never issue a new operation ID to escape uncertainty |
| Concurrent duplicate | Let the unique constraint arbitrate. Roll back the losing attempt and read the committed receipt if available | Equal payload replays the logical result, different payload is rejected |
| Delivery succeeds but sender crashes before marking completion | Retry with the same message identifier and a deduplicating recipient or reconcile externally | One business effect even if several attempts were observed |

A small tracked change can use a single transactional save on a supporting provider. This fragment assumes a new unit of work, application-assigned IDs, validated input, an enforced unique receipt key and a required notification.

```csharp
requestAborted.ThrowIfCancellationRequested();
db.Orders.Add(order);
db.OperationReceipts.Add(receipt);
db.Outbox.Add(notification);
await db.SaveChangesAsync(requestAborted);
return order.Id;
```

The save can be interrupted. Handle ambiguous outcomes and duplicate-key races outside this fragment using the table. Discard failed contexts. Coordinate provider retries with the operation key. Do not send the notification inside a retried persistence delegate. A durable worker uses its own scope, shutdown signal and per-attempt timeout. Track oldest pending age, retries and quarantined messages. Where the recipient cannot deduplicate, describe the residual risk and recovery procedure.

For a new read-only total field, inspect query translation, null and rounding behavior, response shape and older consumers. Omit the receipt and messaging machinery.

## Module boundaries

Orders and Inventory may share one deployment while retaining distinct data ownership. A PlaceOrder slice calls the Inventory reservation contract. Only Inventory updates stock. Keep external framework types out of a domain model that needs independent tests.

| Business constraint | Possible design | Evidence to collect |
| --- | --- | --- |
| An order can be confirmed only with stock in the same commit | Coordinate through the modules' contracts inside an explicitly supported shared local transaction | Inject failure after reservation and verify neither stock nor confirmation survives |
| Temporary pending state is acceptable | Persist a pending order and durable reservation request. Confirm on acceptance, reject or compensate on failure | Duplicate, late and missing replies, reservation expiry, reconciliation owner |
| Independent deployment is demonstrated | Consider separating Inventory after pricing service-owned data, network failure, contract upgrades and on-call responsibility | Deployment history, ownership, latency budget, migration and reversal plan |

A boundary test should permit Orders to reference Inventory.Contracts and reject a dependency on Inventory.Infrastructure. If each is a project, inspect project references and enforce the allowed graph in CI. Within one assembly, inspect type dependencies using the existing architecture-test tooling. Validate the check with a forbidden reference in a temporary fixture. Dependency checks miss direct SQL access, so inspect mappings and database grants separately.

An ADR can keep one deployment today and specify a revisit trigger. For example, revisit if measured release coupling causes the agreed lead-time target to be missed in two successive release periods. Adapt that threshold to the actual operating agreement.

### Model the rule before choosing a pattern

| Evidence | Decision | Check that could change it |
| --- | --- | --- |
| A lookup screen edits a display name under a uniqueness constraint | A small validated use case and database constraint can be sufficient | Two writers must receive deterministic success and conflict outcomes |
| Several transitions share a lifecycle and must agree atomically | Name the aggregate, legal commands and invariant owner in domain language. Keep persistence and remote calls outside pure transitions | Try each command from every relevant state. Add a concurrent write test against the persistence boundary |
| Lists need a join and search shape unlike the write model | Start with a separate query and projection over the same store | Compare query plan, consistency and cost before accepting projection lag and replay operations |
| A projection can lag and the original query misses its measured budget | Define a versioned event, consumer deduplication, checkpoint, rebuild and cutover before adding a second store | Replay out of order, resume after a crash and compare the rebuilt projection against its authoritative source |

Use one ordinary .NET interface where a consumer needs a real boundary, such as a carrier that has different failure semantics and must be replaced in tests. A second interface that only forwards the same methods needs a separate reason. A module API should expose narrow operations instead of a writable DbContext. Test substitutability by running the same success, conflict and cancellation contracts against each supported adapter.

## Latest selection wins

For an interactive Blazor component, bind the language selector to the current choice. Give each load its own cancellation source. Use source identity to guard all visible changes, including error and loading state. The partial component implements `IDisposable`. The loader below returns text asynchronously and may ignore cancellation.

```csharp
private CancellationTokenSource? active;
private bool disposed;
private bool loading;
private string language = "en";
private string? text;
private string? error;

private async Task SelectAsync(string locale)
{
    if (disposed) return;
    using var mine = new CancellationTokenSource();
    var previous = active;
    active = mine;
    language = locale;
    text = error = null;
    loading = true;
    try
    {
        previous?.Cancel();
        var value = await translations.LoadAsync(locale, mine.Token);
        if (active == mine) text = value;
    }
    catch (OperationCanceledException) when (mine.IsCancellationRequested) { }
    catch (HttpRequestException)
    {
        if (active == mine) error = "Translation unavailable";
    }
    finally
    {
        if (active == mine)
        {
            active = null;
            loading = false;
        }
    }
}

public void Dispose()
{
    disposed = true;
    var pending = active;
    active = null;
    pending?.Cancel();
}
```

This example assumes component callbacks on the renderer's synchronization context. Marshal external notifications with `InvokeAsync` and unsubscribe during disposal. Localize the error for a real UI and honor the host's unexpected-error handling. The operation disposes its source on exit. Give the underlying I/O a deadline as a separate protection against stalled work.

- **Component test.** Control responses with two task completion sources. Start A and B. Complete B first and let A return stale data or a failure. Verify selection, text, error and busy state. Repeat with A completing while B is pending, then dispose during B.
- **Prerender.** Keep initialization repeatable. Persist suitable initial state where needed. Initialize DOM resources in interactive `OnAfterRenderAsync` with a first-render guard per instance. Count JS registrations and disposal in a browser. Recreating a component creates a new instance.
- **Static SSR.** Test the HTML, form posts, validation and keyboard access. There is no interactive circuit to reconnect.

## Account changes

Store offline writes under the owning tenant and subject. A queue entry needs an immutable operation ID, schema version, request data, expected resource version, attempt count and status. Minimize local data and protect sensitive fields. Keep tokens out of queue records.

1. Persist the pending operation before acknowledging a local save. Make pending, synced, rejected and conflicted states distinguishable to the user.
2. On sign-out, stop scheduling and cancel outstanding sends. Clear views, cached responses and credentials. Purge or isolate queued work according to the agreed retention policy. Make any loss of unsent changes visible.
3. On restart or account switch, resolve the authenticated identity before opening a queue. Recheck ownership when sending and bind credentials to that session. Never silently substitute the new user's token. A request already in flight may have succeeded. Reconcile under its original owner.
4. Retry transient failures within a budget using the original ID. Resolve stale versions under explicit business policy. Require renewed authorization after expiry. Retain the operation when the outcome is unknown.

Test A saving offline, process termination and B signing in online. Inspect B's local view and a fake transport's request log. Both must exclude A's data. Reauthenticate A and verify the retention policy. If replay is allowed, lose the first acknowledgement and assert a single server-side effect. Run storage and lifecycle checks on each supported OS. A ViewModel test alone covers the state machine.

## Characterization before extraction

Identical operators can hide unrelated policies. These two examples deliberately differ at a midpoint.

```csharp
static decimal Discount(decimal basis, decimal rate) =>
    decimal.Round(basis * rate, 2, MidpointRounding.ToEven);

static decimal Tax(decimal basis, decimal rate) =>
    decimal.Round(basis * rate, 2, MidpointRounding.AwayFromZero);
```

At a rate of `0.10m` and a basis of `10.05m`, the results are `1.00m` and `1.01m`. Also test `10.04m`, `10.06m` and any permitted refunds. These are sample policies. Derive currency precision and rounding from the applicable business contracts.

For an untested legacy operation, substitute a recording notifier and a controllable persistence seam. Run the existing behavior first. Preserve the observed trace while replacing nested conditions with guard clauses.

| Input | Example trace | Other assertion |
| --- | --- | --- |
| Ineligible | No calls | Existing rejection result |
| Accepted | Save, notify | Same persisted values and recipient |
| Save fails | Save attempted once | No notification, original failure mapping |
| Notification fails | Save, notify attempted once | Inspect the actual committed state and returned error |

If three endpoints implement one owner-approved status policy, extract that policy near the owner and retain an entry-point test for each. Count independent rule definitions before and after. Keep a separate change for any newly discovered delivery defect.

## Framework references

Checked 2027-01-01. Use the documentation version matching the application's SDK.

- [EF Core connection resiliency and commit verification](https://learn.microsoft.com/en-us/ef/core/miscellaneous/connection-resiliency)
- [Blazor synchronization context](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/synchronization-context?view=aspnetcore-10.0) and [component lifecycle](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/lifecycle?view=aspnetcore-10.0)
- [.NET MAUI MVVM](https://learn.microsoft.com/en-us/dotnet/architecture/maui/mvvm)
