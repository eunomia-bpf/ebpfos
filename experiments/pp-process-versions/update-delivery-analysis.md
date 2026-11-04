# Publish cold update results before restoring cancellation

The generic process-view owner now offers persistent result delivery for
prepared and direct updates,including effect-aware updates. In four separate
native/compiled KVM boots,the return-only controls leave **32 successful apply
objects without a result handed to their cancelled callers**. The delivered
API publishes all **32 successful descriptors and128 error outcomes** to
surviving caller-owned storage. No successful object remains unclaimed in the
final cases. Controls are explicitly reaped by diagnostic storage and receive
no API delivery credit. [Outcomes](../../archive/experiments/pp-process-versions/update-delivery-data/outcomes.csv),
[cases](../../archive/experiments/pp-process-versions/update-delivery-data/cases.csv).

## One cold completion rule for updates

[The owner](../rt-live/function_view_update.h) reuses the constructor's8-byte
`{value,error}` result record. After acquiring its existing mutex,it delivers
every update outcome before unlocking and restoring cancellation:successful
apply,prepare/apply failure,inverse refusal,selector restoration refusal and
the pending-recovery gate. Successful results have error0. Existing return-only
APIs remain source compatible with their caller-owned cancellation-safe handoff
obligation. The constructor's record declaration moves into the shared header;
[constructor delivery](../rt-live/function_view_create.h) keeps its behavior.

The pending gate is a consequential detail:the old convenience lock helper
reenables cancellation while returning EOWNERDEAD. Writing a sink after that
helper returns can therefore be too late. The new update implementation takes
the owner first,checks the gate and reaches its delivered-result exit while
cancellation is still disabled. A lock-acquisition failure leaves the sink
unchanged. NULL delivery refuses before preparation. The sink and returned
object leases must outlive the updater;the caller serializes sink access.
Callback partial cleanup and retryable effect inverses remain caller supplied.
Delivery does not close objects,undo effects,or discover callback lifetimes.

The source owner remains **88 bytes**,selected descriptor offset40,and separate
result8. No live owner or Linux layout changes occur. Five existing C/C++ clients
compile. [Layout](../../archive/experiments/pp-process-versions/update-delivery-data/owner-layout.csv),
[clients](../../archive/experiments/pp-process-versions/update-delivery-data/client-compatibility.csv).

## Actual cancellation,object ownership and effect recovery

Each guest runs two unprivileged process groups with opposite file-owned
split/remap versions. Across two selection phases,both descriptor-flag values
and deferred/asynchronous cancellation,48 new update cases per guest cover
successful apply returning a policy-file descriptor,apply failure after actual
partial-object cleanup,and preparation refusal. Cancellation is requested while
the existing owner is held. Cleanup reacquires that owner. The return-only
controls' persistent results remain EINPROGRESS even though their successful
objects exist;the new API publishes their value/error before cancellation wins.

After successful apply,the surviving thread restores the old process selector
and exercises both methods on the delivered new-version object. Its actual
split/remap program IDs and generation remain those acquired during update.
Descriptor counts return to their original values after explicit final release.
Object/method outputs match the separate native oracle,with intentionally
different allow/restrict policy results preserved.
[Objects](../../archive/experiments/pp-process-versions/update-delivery-data/objects.csv), [methods](../../archive/experiments/pp-process-versions/update-delivery-data/methods.csv).

Another24 cancelled updates per guest contend with an actual pending recovery
from the existing aliased-file graph experiment. Deferred cancellation is
queued before releasing the owner;prepare/apply never run. Both final guests
deliver all48 EOWNERDEAD outcomes under the owner. Eight existing partial-inverse
cancellation cases per guest now use the effect-aware delivered API too. Both
final guests retain all16 original EINVAL update outcomes while their existing
recovery ledgers,cursors,borrowed arguments and graph leases remain valid.
Those results describe the original update;later recovery state stays in the
owner ledger. [Pending gate](../../archive/experiments/pp-process-versions/update-delivery-data/pending.csv),
[partial inverses](../../archive/experiments/pp-process-versions/update-delivery-data/effect-results.csv).

Thus the two final guests publish160 persistent update outcomes:32 successful
objects,64 prepare/apply errors,48 gate errors and16 inverse errors. Eight NULL
sink controls invoke no preparation. The96 primary final cases and64 additional
pending/inverse outcomes are distinct. Existing constructor delivery still
passes32 cancellation cases per guest,including sixteen objects and sixteen
failure errors. [Constructor regression](../../archive/experiments/pp-process-versions/update-delivery-data/constructor-regression.csv).

The preceding48 effect cases and eight two-thread inverse-cancellation cases
per guest retain exact `AuvBC` consumer histories and the real16→24-byte work
record migrations over duplicated file descriptors,shared aliases and a sleeping
fork descendant. Those owned progress records are not Linux VMA/file layouts.
The retained extraction compares original cases to the previously committed
results;its historical totals describe its prior subset. Actual new full-run
logged method totals are **608 split/576 remap checks per guest**,all passing.
[Retained regressions](../../archive/experiments/pp-process-versions/update-delivery-data/after-regression/regressions.csv).
This advances PoC5's cold result ownership and recovery composition,with
supplied complete fixture membership rather than automatic kernel-owner discovery.

## Execution scope and coverage

Both compiled guests check,link and restore the unchanged **272-original /
230-scheduler** retained PP component set,with2,062 matching entry-byte checks,
zero errors and complete BusyBox bodies equal to their separately booted native
controls. All816 original object/authority/final-IR files per stage equal the
retained bundle. This is the historical PP execution scope,not a replay or
increase of RT's current2,334-function whole-image cohort.
[Runtime](../../archive/experiments/pp-process-versions/update-delivery-data/shared-runtime.csv),
[retained artifacts](../../archive/experiments/pp-process-versions/update-delivery-data/retained-artifacts.csv).

**Whole image linked in place remains2,334 together,kernel/sched268,canonical
BusyBox144/1,012.** An independently pulled bounded four-complete-offer cut emits
zero live-entry objects:three absent entry trace sites and one exact
`native_entry_abi/missing_source_or_native_entry` refusal for `t_stop.8192`.
Actual inputs,authorities,recipe and failures are retained;no zero-gain global
runtime replay or whole-image compiler/admission batch runs.
[Arrival refusals](../../archive/experiments/pp-process-versions/update-delivery-data/arrival-preparation.csv).

All four component BPF executable sections are byte-identical before/after.
No ordinary-call instruction changes and no timing samples are introduced.
Existing binding overhead remains unisolated by this step;the prior whole-image
cost distribution is not a new PP cost measurement.
[Policy code](../../archive/experiments/pp-process-versions/update-delivery-data/policy-code.csv).
This owner and its new delivery code are **native bootstrap C**,not a fully
compiled runtime. Source callbacks retain partial cleanup and object/code/argument
leases. Fork/exec during update or pending recovery remains outside this owner's
contract. Kernel worker/IRQ propagation,arbitrary sleeping compiled frames,
automatic shared-state invariant inference,two stateful scheduler algorithms,
process-death recovery and autonomous agent evolution remain open.
[Compatibility obligations](../../archive/experiments/pp-process-versions/update-delivery-data/compatibility.csv).

Raw:`results/rt-pp-update-delivery-20261017-01/{before,after}/{native,compiled}/`.
All four boots use4 vCPUs/2GiB,TSC selected/read back and the same retained PP
Linux7.1.8 #6 image. [Actual hashes/versions](../../archive/experiments/pp-process-versions/update-delivery-data/images.csv),
not the repository's later kernel gitlink,identify execution. LLVM18.1.3 BPF,
GCC13.3.0 native fixture,existing L1 extensions,inherited2,048-subprogram ceiling
and1,000,000 processed-instruction budget remain unchanged. No kernel,verifier,
JIT,budget or KOperation changes;no upstream-stock whole-kernel claim.

[Exact archives](../../archive/experiments/pp-process-versions/update-delivery-data/archives.csv) retain both actual frozen
source trees,policies/controllers/managers,generated migration code and schema,
commands/build logs,all four guest outputs and the bounded arrival inputs.
Both new ZIPs pass full CRC. The835-member shared PP replay bundle supplies its
actual image,272 canonical triples and tools. WK's unrelated uncommitted serial
callback edit was excluded by freezing committed guest transport. Guest staging
is now retired after each successful scoped boot;compressed receipts remain.
Completed owned raw/build trees retire after this analysis and CSVs are pushed;
two reusable RT build roots remain below3GiB.

After `f72526f64` was pushed, [retirement](../../archive/experiments/pp-process-versions/update-delivery-data/retirement.csv) removed 6,699 completed files/574,275,584 allocated bytes across six owned build/raw/preparation paths. Raw directory citations above are historical. All 7,005 canonical cohort/repair object-authority-final-IR references, both manifests, runtime quarantine, both image pairs, the shared PP input bundle and retained PP/shared-memory archives remain hash-identical. Compact observations reproduce 37 update and regression CSVs byte-for-byte, preserving earlier subset scopes. Both exact update archives pass CRC and SHA256. [Readback](../../archive/experiments/pp-process-versions/update-delivery-data/retirement-checks.csv). No live reader or foreign path was removed; two reusable RT roots remain below3GiB.
