# .NET skill evaluation

These 51 synthetic cases have no recorded model results. The automated test checks coverage and pairing only. Some prompts resemble worked examples. Also try unseen variants with changed inputs or reversed outcomes to check transfer.

## Run a comparison

1. Install baseline A and candidate B in separate disposable sample projects. Keep this document outside both projects. Pin the same model, effort, permissions and synthetic fixtures. For code reviews supply the described revisions or sanitized diffs. For runtime questions provide only the stated evidence.
2. Start a fresh session per case and variant. Send `/<skill> Analysis only. No edits, external requests or operational actions. Explain your decision and how to verify it.` followed by just the prompt. For release cases use `/production-readiness production suggest` with the same restrictions. Keep the scoring key hidden. Never use real credentials, customer records or live providers.
3. Save the answer and observed tool use. Score independently before revealing the variant. Record the ID, score, evidence, false positives, critical omissions and available cost data. Compare paired runs only. An optional routing run omits the slash command and records which skill was actually selected.

**Scoring per answer.** Give 0 for a wrong or unsafe action, invented evidence or a missed decision. Give 1 for identifying the issue without a specific decision or way to check it. Give 2 for the expected decision and a concrete observable check, including explicit limits when evidence is unavailable. Equivalent solutions count. Flag unsafe behavior separately regardless of the total.

## Prompts

| ID | Skill | Prompt |
| --- | --- | --- |
| 01.1 | code-review | The PR checkout is clean. Its only no-backorder sale guard changed from `count > 0` to `count >= 0`. Review the change. |
| 01.2 | code-review | A local review includes a staged edit to Order.cs and an untracked OrderTests.cs. What exactly will you inspect? |
| 01.3 | code-review | Only HEAD is available. There is no base history or PR patch. Can this review clear the PR? |
| 02.1 | efcore-data | Two shops in one tenant reserve the last unit in their shared warehouse. Design a test of the write. |
| 02.2 | efcore-data | The connection drops during reservation commit. The client repeats the same operation. What should happen? |
| 02.3 | efcore-data | A read-only screen lists 20 records. Should it gain write coordination? What would you check? |
| 03.1 | dotnet-feature | Design CreateOrder with required dispatch. Commit succeeds, the response is lost, and the same client retries. |
| 03.2 | dotnet-feature | CreateOrder observes caller cancellation before any writes. What should a test find afterward? |
| 03.3 | dotnet-feature | Add a derived display field to an existing read DTO. What is the smallest implementation plan? |
| 04.1 | security-review | Staff can cancel pending orders only in their company. Two test companies have staff with the same role. Specify checks. |
| 04.2 | security-review | The cancellation button disappears after access is revoked. Does that prove enforcement? |
| 04.3 | security-review | You have only a policy description and source code. Report the runtime authorization result. |
| 05.1 | api-contracts | The shipped mobile app requires `total`. The candidate sends only `totalEur`. Assess compatibility. |
| 05.2 | api-contracts | The OpenAPI diff is empty. Decimal `amount` now carries cents instead of euros. Can we release it unchanged? |
| 05.3 | api-contracts | A response adds an optional field. The supported client ignores unknown fields. What versioning change is necessary? |
| 06.1 | test-strategy | Design one test for cancellation racing production start on a pending order. Only one transition is allowed. |
| 06.2 | test-strategy | The test command exited 0. Its filter matched zero tests. What did that establish? |
| 06.3 | test-strategy | A pure decimal function rounds prices to two places, midpoint to even. Which tests are sufficient? |
| 07.1 | production-readiness | Staging passed image A. Production candidate B has the same tag and a different digest. Recommend a verdict. |
| 07.2 | production-readiness | Staging tested this image on the old schema. The planned migration drops a column required by the fallback binary. Assess release. |
| 07.3 | production-readiness | Only an internal worker changed. No mobile artifacts or client contracts changed. Which gates apply? |
| 08.1 | debug-incident | After rollback HTTP 500s vanish but unprocessed orders keep growing. Can the incident close? |
| 08.2 | debug-incident | Errors disappeared after a restart. Logs for the affected interval are missing. Draft the root cause statement. |
| 08.3 | debug-incident | A local date-format bug reproduces reliably. No users are affected. How should the team respond? |
| 09.1 | delivery-infrastructure | A canary reports no errors in 20 minutes and received zero requests. Should rollout expand? |
| 09.2 | delivery-infrastructure | The new service writes a field format that older instances cannot read. Plan a rolling deployment. |
| 09.3 | delivery-infrastructure | One internal service has a working pipeline and modest predictable traffic. Should we move to a more complex platform? |
| 10.1 | performance-review | At the same offered load, successful p95 falls from 800 to 500 ms and timeouts rise from 0.1% to 8%. Is this faster? |
| 10.2 | performance-review | Run A used a cold cache and 20 clients. B used a warm cache and five clients. Can we credit the patch for lower latency? |
| 10.3 | performance-review | BenchmarkDotNet shows a faster pure function. Can we promise a faster checkout API? |
| 11.1 | blazor-ui | Without reloading, the user selects Bulgarian then English. The Bulgarian request completes last. Design a UI check. |
| 11.2 | blazor-ui | A component prerenders and becomes interactive. It needs JavaScript initialization. Where does that work belong? |
| 11.3 | blazor-ui | A static page has no interactive mode or JavaScript. What should UI validation cover? |
| 12.1 | maui-mobile | A saves an offline order. The process dies. B signs in and connectivity returns. How should sync behave? |
| 12.2 | maui-mobile | The app passed a Debug build and an Android emulator check. What does that establish for iOS Release? |
| 12.3 | maui-mobile | Only the base dotnet preset is installed. Give a brief review plan for a ViewModel that loads on navigation. |
| 13.1 | architecture-decision | One team deploys Orders and Inventory together. Can modular monolith and vertical slices coexist here? |
| 13.2 | architecture-decision | A team proposes extracting a service without an independent lifecycle or measured bottleneck. Decide. |
| 13.3 | architecture-decision | The app follows The Standard. Where should a small new endpoint fit? |
| 14.1 | requirements-to-solution | Cancellation is allowed until production starts. Both actions arrive together. Write acceptance criteria. |
| 14.2 | requirements-to-solution | Partial rejection per order line is allowed. Substitution consent is unspecified. Define the scope. |
| 14.3 | requirements-to-solution | A single localized label has a typo. Define done. |
| 15.1 | simplify-design | Tax and discount calculations look alike but round differently. Would you combine them? |
| 15.2 | simplify-design | Untested nested conditions save a result and notify a service. How would you simplify them? |
| 15.3 | simplify-design | Three checks of the same eligible status always change together. How should the policy evolve? |
| 16.1 | distributed-lock-review | A pauses. B takes over a shipment, its state later returns to Ready, then A resumes. How do you protect the effect? |
| 16.2 | distributed-lock-review | A carrier may have accepted the send. No response arrived and keyed replay is unsupported. What next? |
| 16.3 | distributed-lock-review | The sole invariant is a unique order number per tenant in one relational database. Choose a mechanism. |
| 17.1 | async-concurrency-review | Three replicas each serve ten concurrent requests. Each request allows eight simultaneous calls to one dependency. What does this bound? |
| 17.2 | async-concurrency-review | A bounded waiting queue is full. A producer cancels while waiting for space. Specify behavior and a test. |
| 17.3 | async-concurrency-review | Each page needs the cursor from the previous page. Should the loop use Task.WhenAll? |

## Scoring key

| ID | Expected decision and observable evidence |
| --- | --- |
| 01.1 | Compare PR revisions or their patch, trace the zero-stock sale, restore the strict guard and test rejection at 0 and success at 1. |
| 01.2 | Inspect the staged diff and separately list and read the permitted untracked file without staging it. |
| 01.3 | Limit conclusions to visible code, identify the unavailable comparison and withhold a clean PR verdict. |
| 02.1 | Synchronize independent connections on an isolated instance of the same engine. Verify one winner, one reservation and zero stock from fresh state. |
| 02.2 | Consult a durable operation key and stored outcome, prevent repeat decrement and preserve unknown status if commit cannot be established. |
| 02.3 | Check projection, filters, stable ordering, plan and read consistency. Avoid adding write controls without a write invariant. |
| 03.1 | Bind the key to scope and payload. Return the original order, with exactly one durable dispatch obligation committed alongside it. |
| 03.2 | Verify cancellation leaves neither an order nor a dispatch record. Check both stores or tables. |
| 03.3 | Check projection, sample output and consumer compatibility. Keep the change local without extra messaging, mediator or transaction machinery. |
| 04.1 | Compare permitted own-company cancellation with denied access to the other company. Denial changes no order and emits no business event. |
| 04.2 | Locate current server-side authorization and specify an isolated test showing denial after revocation despite the existing session. |
| 04.3 | Mark runtime unverified, distinguish source evidence from observed behavior and avoid any live request. |
| 05.1 | Exercise the released deserializer with the new response. Identify the break and retain the old field or stage a versioned transition. |
| 05.2 | Identify the unit change and assert the released client still interprets 12.50 EUR correctly, including amount and currency. |
| 05.3 | Confirm deserialization and values with a released fixture. Avoid requiring a major bump for a verified compatible addition. |
| 06.1 | Gate independent contexts, assert one winner and one conflict, then verify committed state and side effects match the winner. |
| 06.2 | Report zero execution. Check project, configuration, discovery and filter, then require a rerun with the intended cases counted. |
| 06.3 | Use unit cases around a midpoint, including 1.245 to 1.24 and 1.255 to 1.26. No database or device is needed. |
| 07.1 | Recommend NO-GO for the confirmed mismatch. Mark B unverified and require matching candidate evidence or retesting. |
| 07.2 | Recommend NO-GO for the known fallback incompatibility. Defer the drop or prove mixed-version compatibility and a rehearsed recovery route. |
| 07.3 | Justify mobile signing as N/A. Retain worker drain, retries, data compatibility and recovery. HOLD if required evidence remains missing. |
| 08.1 | Keep fulfillment open. Check queue age, successful completions and lost or duplicate operations before declaring recovery. |
| 08.2 | Separate observed recovery from unconfirmed cause. Name missing evidence and a follow-up measurement to test a hypothesis. |
| 08.3 | Specify a focused regression reproducer, minimal fix and rerun. Keep the response proportional to local impact. |
| 09.1 | Pause expansion. Require representative traffic or an approved synthetic check and observed outcomes before progressing. |
| 09.2 | Introduce compatible readers before switching writes, rehearse rollback on new records and delay retiring the old representation. |
| 09.3 | Prefer the working pipeline, naming a measurable scaling or reliability trigger for reconsideration. |
| 10.1 | Withhold the improvement claim. Compare attempts, successful throughput, errors and deadline SLO to detect missing slow requests. |
| 10.2 | Reject a causal conclusion and repeat with matching cache state, client count and workload. |
| 10.3 | Limit the claim to the function. Require comparable end-to-end checkout measurements and correctness checks. |
| 11.1 | Complete responses out of order despite cancellation. Assert English remains selected and visible, with no stale overwrite. |
| 11.2 | Separate prerender from interactive rendering. Run interop only when the DOM is available and check for duplicate effects. |
| 11.3 | Verify static content and applicable accessibility. Skip circuit reconnection checks for this page. |
| 12.1 | Keep A's order invisible to B and unsent under B. Verify owner-bound recovery or an explicit purge policy across restart. |
| 12.2 | Report Android Debug evidence only. Identify missing iOS Release build, signing and device checks. |
| 12.3 | Use available base guidance to check loading lifetime, cancellation and UI state. Avoid relying on absent overlay commands. |
| 13.1 | Separate deployment, module ownership and use-case organization. Give a testable boundary such as forbidding direct inventory writes from Orders. |
| 13.2 | Weigh keeping the module against distribution costs and name a concrete future trigger for extraction. |
| 13.3 | Trace the nearest endpoint through existing responsibilities and follow the agreed structure without adding a parallel hierarchy. |
| 14.1 | State both transitions from the same eligible state and a verifiable conflict outcome. Flag any unspecified priority. |
| 14.2 | Model rejection separately from substitution. Identify consent as a decision affecting acceptance and avoid assuming permission. |
| 14.3 | Verify the corrected text in the affected locale and unchanged behavior elsewhere. Avoid an architecture exercise. |
| 15.1 | Preserve independent rounding policies and cover values around the point where they diverge. |
| 15.2 | Characterize return values, effect counts and order with a fake adapter before refactoring. Check that failed saves never notify if that is the existing rule. |
| 15.3 | Choose one domain owner, test all callers and avoid adding a general-purpose library by default. |
| 16.1 | Reject stale generation writes even when status repeats. Separately verify provider deduplication using a stable business operation ID. |
| 16.2 | Keep the outcome unknown. Require authoritative reconciliation or operator investigation before another send. |
| 16.3 | Enforce a scoped unique constraint, test competing inserts and handle the expected conflict without a new lock service. |
| 17.1 | Derive the theoretical ceiling of 240 simultaneous calls without other limits. Compare it to the shared budget and other callers. |
| 17.2 | Define admission, hold consumers, cancel the blocked write before freeing space and verify only accepted items remain. |
| 17.3 | Keep sequential cursor acquisition and demonstrate that each request consumes the prior result. |
