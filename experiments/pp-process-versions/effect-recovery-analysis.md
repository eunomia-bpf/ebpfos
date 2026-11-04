# Retain effect recovery before restoring a process view

The generic view owner now runs an optional effect inverse before restoring
its saved selector. An inverse that refuses after partial progress stays
retained with its argument, old-view descriptor and recovery error; constructors
and further updates refuse until recovery completes. Two final separate
native/compiled KVM guests pass **96 cases**, preserve **480 consumer bytes**
with exact `AuvBC` histories, and block **96 acquisition attempts** while
recovery is pending. This is a next step toward
[acceptance PoC #5](../../docs/poc-review-2026-10-17.md#Gaps-and-the-next-experiments).

**Scope:** the new owner and effect/migration callbacks are native bootstrap
C. The existing split/remap component methods are verified eBPF in the compiled
arm. The live16→24-byte layouts are owned runtime work-progress records in
real shared file mappings, not Linux's VMA/file/task layout. Full compiled
runtime composition and automatic discovery of every kernel owner, sleeping
frame and queued callback remain open. Whole-image coverage is **2,192 linked
in place** in the separate [arrival batch12](../rt-live/image-intake-analysis.md).
This PP replay uses its retained272-function/230-scheduler image and adds zero
source-function coverage.

## Cold update and recovery

`rt_function_view_update_effects` and its prepared variant add an inverse
callback to the existing serialized owner. The legacy API retains its original
selector-only contract. Preparing the candidate and pinning the old view still
precede publication. If apply fails, the effect inverse runs under the same
owner before selector restoration. Its successful completion permits restoration
and descriptor release; a refusal retains the callback/argument and both graph
leases. Recovery resumes that inverse first. Once it finishes, a later selector
restore failure does not rerun the completed inverse. An absent inverse refuses
before preparation in the new API. Ordinary object-method calls use this API
neither before nor after the change.

The caller supplies a retryable inverse with its own completed cursor and keeps
its argument, objects/storage and callback code alive through recovery. A
successful inverse means all provisional work is safe to leave; it does not
mean already-delivered Linux I/O disappeared. Callback cancellation remains
deferred under the owner. Fork/exec and independent manipulation of owned
selector/backup slots during update or pending recovery remain outside the
owner contract. All five existing C/C++ clients compile with the expanded
initializer. [Client builds](../../archive/experiments/pp-process-versions/effect-recovery-data/client-compatibility.csv).

The x86_64 owner grows64→88 bytes while the selected descriptor stays at40.
Users rebuild the source owner. Migration of an already allocated64-byte owner
is not implemented. Linux's112-byte file-operations policy representation stays
unchanged. [Owner layout](../../archive/experiments/pp-process-versions/effect-recovery-data/owner-layout.csv).

## Actual alias graph, sleeping call and escaped output

Two unprivileged BusyBox process groups retain opposite file-owned split/remap
versions. Each case has an existing policy file, a duplicated descriptor, two
shared aliases of its backing, a forked child retaining those aliases and old
file/view leases, and a candidate policy file with two more shared aliases.
The parent observes its child sleeping in the native pipe read before update.
The cold owner alone accesses the work records; the child is gated until the
old layout has been restored. This is supplied complete membership for this
bounded graph, not automatic Linux alias discovery.

The existing BTF migration compiler generates forward/reverse copies between
`{accepted, delivered}`(16 bytes) and `{reserved, delivered, accepted}`(24 bytes),
with `reserved=0`. Generated size/offset assertions match both actual ELF BTF
layouts. The reverse checks the current default before any target store.
Regenerating emits byte-identical C. Both directions execute natively inside
the cold callbacks; no new eBPF migrator admission is claimed.
[Migration](../../archive/experiments/pp-process-versions/effect-recovery-data/migration.csv).

After candidate selection and record migration, apply writes `A`. The child
consumes it, independently writes `uv` into the same pipe, then acknowledges
and sleeps on the continuation gate. Apply writes `BC`, leaving `uvBC` queued,
with its own accepted/delivered progress3/1, then refuses. Recovery cleans only
its provisional candidate aliases/file and projects the **current** progress
back to the old layout. It drains no pipe bytes and resets no observed progress.
After recovery, continuation supplies no duplicate write; the child receives
exactly `AuvBC`, including its independently produced `uv`, and both parent
aliases show final progress3/3. This is not a general selective pipe inverse
or a protocol for retracting consumed output.

## Failure positions and bounded results

Every guest runs six modes × two descriptor flags × two phases × two groups:
48 cases. The final native and compiled arms agree on every case, method,
selector, flag and consumer observation.

| Mode | Actual failure | Final-owner behavior |
|---|---|---|
| Before selection | Preparation returns `EAGAIN` | No apply or inverse; old selection stays |
| Selected, no effects | Apply returns `ECANCELED` | Empty inverse then selector restoration |
| After migration and delivery | Apply returns `ECANCELED` | Current3/1 progress projects back; output remains |
| After one alias cleanup | Real unaligned `munmap` returns `EINVAL` | Keep cursor1 and callback; failed retry preserves both; repaired retry completes |
| After complete effect inverse | Actual `RLIMIT_NOFILE` makes selector `dup3` return `EBADF` | Keep old descriptor; retries do not rerun the completed inverse |
| Inverse domain invalid | Generated reverse returns `ERANGE` for reserved1 | Keep cursor2/new layout; repair the declared default under the owner, then retry |

Across the two final guests there are **32 pending effect inverses and16 pending
selector restorations**. Each refuses both a constructor and a prepared update
before either callback runs; all96 acquisition refusals pass. Failed retries
retain the same close-on-exec old descriptor. Successful retries restore the
exact descriptor flags and old selection; later idempotent recovery leaves a
freshly opened descriptor and completed inverse count untouched. Four NULL
inverse controls per final guest refuse before apply.
[Cases](../../archive/experiments/pp-process-versions/effect-recovery-data/cases.csv), [outcomes](../../archive/experiments/pp-process-versions/effect-recovery-data/outcomes.csv).

Existing files continue executing both methods during pending recovery. After
recovery, old and newly constructed files both bind the restored methods. Each
final guest checks448 real splits/416 remaps, including the unchanged208/176
selector-recovery/success/exec regressions. The separately extracted original
128/96 concurrency subset also passes. Method returns match native for each
actual shared/private VMA and policy version. The original program-ID lifetime
checks still observe both compiled graphs absent after their final child VMA
owners release; no physical JIT-memory reclamation is claimed.
[Methods](../../archive/experiments/pp-process-versions/effect-recovery-data/methods.csv), [bindings](../../archive/experiments/pp-process-versions/effect-recovery-data/objects.csv),
[regressions](../../archive/experiments/pp-process-versions/effect-recovery-data/regressions.csv),
[lifetime subset](../../archive/experiments/pp-process-versions/effect-recovery-data/after-regression/lifetime.csv).

Two additional native/compiled control boots use the exact legacy owner with
the same new stimulus. For the32 post-effect cases per guest it leaves the
work record in the new layout, without an API inverse. The fixture records
that result and performs an explicit manual repair before continuation; that
repair receives no API rollback credit. The old API never promised external
effect rollback, so this control extends its known limitation rather than
claiming a violated legacy guarantee. All192 cases from all four boots remain
extracted separately; control totals are400 splits/368 remaps per guest.

## Compatibility obligations and remaining closure

Representation is checked by generated BTF-derived copies and their inverse
domain. A single cold owner serializes constructors, updates and recovery;
source-specific object/storage membership and the parked layout users are
supplied by the fixture. Both graph leases, argument storage and candidate
references survive partial cleanup. Completed output and unrelated producer
bytes remain accepted work. Existing native VMA/file locks and ownership stay
Linux's implementation. A native pipe sleeper and queued bytes exercise this
recovery path; they do not establish kernel workqueue, timer, IRQ/NMI callback
coverage, arbitrary suspended compiled frames or global migration of all
processes sharing a changed kernel type. [Obligations](../../archive/experiments/pp-process-versions/effect-recovery-data/compatibility.csv).

No new kernel service, verifier, interpreter, JIT, budget or KOperation is
introduced. Four executable BPF ELF sections are byte-identical between control
and new owner; no ordinary component-call instruction changes. This is an ELF
comparison, not a new JIT-cost result. Functional-only runs add zero timing
samples. Isolated per-call overhead remains unmeasured by this step.
[Policy bytes](../../archive/experiments/pp-process-versions/effect-recovery-data/policy-code.csv),
[retained runtime checks](../../archive/experiments/pp-process-versions/effect-recovery-data/after-regression/shared-runtime.csv).

Raw: `results/rt-pp-effects-20261017-01/{before,after}/{native,compiled}/`.
All four KVM boots pass on the same Linux7.1.8 #6 image, four vCPUs/2GiB,
TSC read back, with actual LLVM18.1.3 BPF output and GCC13.3.0 native fixture.
The retained L1 verifier/extensions and inherited2,048-subprogram ceiling
(upstream256) remain; the processed-instruction budget stays1,000,000.
Both compiled arms independently check/link/restore all272 retained originals
with2,062 matching entry-byte observations and zero runtime errors. Their
complete BusyBox bodies equal their respective separate native controls.
[Image identities](../../archive/experiments/pp-process-versions/effect-recovery-data/images.csv),
[compiled programs](../../archive/experiments/pp-process-versions/effect-recovery-data/after-regression/programs.csv).

Initial host diagnostics missed the SDK libbpf include, the existing tool's
exception flag and its BTF model implementation; a dependent fixture build
then lacked the not-yet-generated header. The existing migration build recipe
supplies those dependencies. All four host failures remain recorded, with no
execution credit. The four first complete KVM boots pass.
[Diagnostics](../../archive/experiments/pp-process-versions/effect-recovery-data/diagnostics.csv).

The checked `source-inputs.zip` retains frozen old/new source closures, actual
workers/controllers/managers/policies, generated migration/schema/tool,
commands and build/refusal logs. It reuses the retained835-member PP bundle
for the actual image and272 original artifacts instead of duplicating them.
[Exact replay](../../archive/experiments/pp-process-versions/effect-recovery-data/archive.csv), [selected inputs](../../archive/experiments/pp-process-versions/effect-recovery-data/inputs.csv).
Raw/build copies retire after this analysis and its small CSVs are pushed;
two RT build roots remain under3GiB.

After `78660f5aa` and arrival `bad1cc330` were pushed, RT retired only the completed effect replay build and its four guest-export trees as part of the [joint cleanup](../../archive/experiments/rt-live/image-intake-data/batch-12/retirement.csv). These raw citations are now historical. Exact frozen source/controllers/migration replay, the835-member shared PP bundle, all CSVs, both execution-image inputs and canonical2192 references remain checked and hash-identical. Two reusable RT build roots remain.
