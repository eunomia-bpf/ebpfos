# Shared immutable-state versions and complete-unit selection

Raw: `results/rt-distinct-components-20261018-01/`.

Initial checkpoint (landed87c8ccea6). The operator starts a fresh compatibility PoC at 2026-10-18 21:18 UTC, with a
six-hour deadline of 2026-10-19 03:18 UTC. Neither that PoC nor either complete
functional path is accepted by this step. The existing whole-image checked
union remains **3,568 linked names**; the 28 linked entries here are all repeats.
Calls, individual function differentials and per-call median/tail cost are
unmeasured. Separate native/compiled KVM workload outputs agree.

## A complete request cannot silently install a partial component

The shared named global/task service accepts `require_all: true` on link,
link_all and unlink. Every requested member receives its ordinary current-image
load and native entry/context checks before publication. Any refusal returns
-ECANCELED and preserves the binding set and rollback history. Eligible but
unpublished changes report component_incomplete while preserving their last
completed preparation stage. This introduces no ordinary-call operation and
makes no claim of atomic visibility for independent global entry journals.
It checks selection completeness, not cross-version semantic compatibility.
[Command](../rt-component-runtime/README.md).

The final native/compiled KVM pair validates an incomplete request at zero
bindings, then an ordinary partial selection of all 28 eligible entries. An
incomplete unlink preserves those 28 entries. Healthy unlink/rollback/rollback
finishes **28→0→28→0**, with 140 matching entry-byte observations and 56 decoded
direct targets. Every native prefix restores. Eight workload windows (one
native, seven compiled) have identical bytes. No entry observer was attached.
[Requests and replies](../../archive/experiments/rt-live/distinct-components-20261018-01-data/live/named-commands.csv),
[selection states](../../archive/experiments/rt-live/distinct-components-20261018-01-data/complete-selection.csv),
[entry checks](../../archive/experiments/rt-live/distinct-components-20261018-01-data/live/readback.csv).

An earlier KVM pair passes the same switching/control sequence but overwrites
the cold eligibility stage when refusing the whole request. The old report also
rejects expected negative command replies. Preserve that pair as complete-run;
it earns no independently published cohort. The final controller keeps the
completed stage, and the common reader checks the exact retained requests and
full replies, including expected errors. A later resident publication requires
an earlier matching candidate's actual cold-preparation receipt. Historical
tables without full command receipts still require success throughout. The
reader continues to reject fabricated active sets, missing restores, wrong
jumps, failed admission receipts and false hit counts. Nineteen relevant host
controls pass. No refusal is relabeled as a successful admission.

## Functional scope and actual failures

The native archive yields 454 symbol candidates in fs/pipe.c, mm/slub.c,
mm/page_alloc.c and mm/slab_common.c. Source extraction identifies **351 real
original definitions**; 103 assembler/linker labels have no C definition and
are reported separately. This is four source units, not a whole-image batch.
The pipe unit has 46 definitions,36 compile,6 completely admit and4 link. The
allocation cut has305 definitions,227 compile,33 completely admit and24 link.
These three allocation units do not establish the transitive allocation closure;
no complete-path denominator is inferred from these unit counts. One split_page
own-body admission is not a complete load and receives no complete-admission
credit. [Every symbol and stop](../../archive/experiments/rt-live/distinct-components-20261018-01-data/path-inventory.csv),
[counts](../../archive/experiments/rt-live/distinct-components-20261018-01-data/path-counts.csv).

The 28 bindings are four pipe helpers and 24 allocator/helper/probestub entries.
Neither pipe's read/write/create/lifetime path nor the allocation path has
become one complete verified unit. The refused complete request includes the
103 nonfunction symbols; excluding those does not remove the unresolved real
path members. Native-callee availability, callback target sets, assembly and
storage/type obligations remain. No native fallback or successful partial
selection is credited as a complete component.
[Per-name final outcomes](../../archive/experiments/rt-live/distinct-components-20261018-01-data/outcomes.csv).

## Fix the shared current-task producer class

Twenty-three of the 38 storage stops name current_task. The existing compiler
required a source template initializer before selecting the already checked
current-task read producer. That read gets its capability from the existing
L1 KOperation's checked return, independently of a source initializer. Select
it after actual native/source BTF and debug-type matching, before the separate
initializer-dependent storage binding. **No native storage binding, writable
field right or non-null assertion is added.** Direct/template writes remain
subject to the original initializer and authority checks. Wrong types, absent
debug information, unrelated sections/symbols, const/TLS objects and forged
metadata still refuse; repeat binding revalidates the actual image. Nine new
controls and all26 existing per-CPU symbol controls pass.
[Controls](../../archive/experiments/rt-live/distinct-components-20261018-01-data/producer-controls-final.csv).

A matched compiler-only replay of all23 affected originals advances **0→18
compilations**. Two now reach existing assembly refusals, two retain other
storage obligations and anon_pipe_write reaches an unresolved callback target
set. This comparison performs no new KVM admission or linking; it is not a
headline gain. [All23 results](../../archive/experiments/rt-live/distinct-components-20261018-01-data/current-task-class.csv).

The compatibility experiment proposes scalar converted-ID writes and bounded
stack-batched conversion/copy at the already-linked getgroups syscall entry.
Both read unchanged credential/group layouts. Before this repair both stop on
current_task. Afterwards scalar reaches the existing checked user-write binding
obligation, while batched compiles but its actual load refuses the absent
_copy_to_user declaration. Neither version is running or accepted. The pending
image adds only the two existing low-level user-write declarations, with all
original pointer/size/context contracts retained. An initial image-builder
launch used a frozen source tree as its git root and failed before build/KVM;
the retry uses the shared image entry point and a fixed kernel commit.
[Version progress](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups-progress.csv).

The executable image is L1 Linux7.1.8#6 at kernel ed435a749; Clang/LLVM18.1.3
and unchanged verifier limits are used. The original 454-source run uses the
frozen3ec4cbcff compiler plus landed first-stage source-control0acf73a4a.
The producer replay changes only the two plugins containing that binder. The
native oracle boots separately and loads no target graphs. The final control
pair and prior diagnostic pair are real KVM boots; the source admission guest
is a separate scoped KVM run. No new KOperation, verifier semantics, proof
budget, JIT, interpreter or code cache is introduced.
[Identities](../../archive/experiments/rt-live/distinct-components-20261018-01-data/identities.csv).

Disk: after the preceding evidence was pushed, retire the prior native-image
build (exact inventory in the previous step's image-build-retirement.csv),
retaining only the five byte-identical active inputs under
/workspaces/canonical/rt-single-record-20261018-03/. The two current RT builds
remain under3GB each and are active inputs to this step.

## Distinct algorithms concurrently reading one real kernel object

Follow-up within the six-hour window: the **bounded read-only group-list case
passes**. This does not close full acceptance PoC6 or either functional path.
The shared command compiles the unmodified configured `kernel/groups.c`
`__x64_sys_getgroups` baseline automatically from a function-name list. The
alternative gathers two converted GIDs into one64-bit user write with a scalar
odd tail and scalar fault recovery. Its real private conversion helper is
retained. Both complete graphs admit and execute at the original syscall entry
in two process groups on one kernel, not a test entry. The existing L1
per-task binding mechanism is reused; this step adds no ordinary-call routing
operations and makes no claim that the remaining existing routing cost is zero.

The common source frontend now offers `--component-closure`: standard recursive
LLVM extraction retains actual direct callees from the configured source unit,
then ordinary compilation and verification check the entire resulting graph.
No native-forwarding stub or bytecode edit is used. Name intake follows ELF
strong-over-weak resolution, fixing the actual kernel/sys_ni.o weak versus
kernel/groups.o strong ambiguity without falling back if the strong recipe is
missing. Twenty-seven relevant host controls pass. Outside-unit dependencies
and indirect callback closures remain explicit obligations.

The shared launcher initializes one257-ID group list before forking both
controllers; exec workers form distinct process groups. In
`results/rt-distinct-components-20261018-01/groups-observed-final/`,18 object
records from six selected PIDs show **one identical nonzero group_info address**,
six credential objects and one user namespace. Sixteen measured query windows
across the two final native/compiled pairs overlap between groups. The removable
entry observer records **3,324 actual compiled calls** at the selected PIDs;
no native-phase PID contributes. These counts combine worker and execed BusyBox
`id -G` calls; they do not independently attribute calls to BusyBox.
[Objects](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/objects.csv),
[processes](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/processes.csv),
[overlap](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/overlap.csv),
[checked shared reader](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/live/readback.csv).

Compatibility rests on unchanged representation and immutable shared kernel
state: both good versions have zero native field-write authority records. Normal
fork/credential references retain the object; synchronous children drain before
selection changes, both code leases remain resident, and there is no new lock
order or asynchronous callback. Each session exercises1→1(refusal)→0→1→0.
The deliberately incompatible count writer fails the **actual current-image
verifier** with `pointer store: destination is not writable` (one field record).
Offering that refused candidate returns not_verified_current_image and
require_all returns−125, preserving the active version. This uses existing
verification/selection checks, not a new name-specific compatibility gate.
[Admission](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/source-admission.csv),
[full command receipts](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/live/named-commands.csv),
[obligations and limits](../../archive/experiments/rt-live/shared-groups/README.md).

An extra fault-prefix check found a genuine bug before publication. The first
paired implementation lost the255th valid ID when a64-bit store crossed a
protected page, whereas Linux's scalar algorithm copied it. That actual failed
KVM pair remains `groups-odd-before`, with its failed exec preserved. On pair
failure the revised implementation retries the two original scalar writes in
order. The final pairs check both even256-ID and odd255-ID fault prefixes,
count, invalid/negative/short/larger arrays and every successful returned ID.
They yield **16 byte-identical output comparisons, zero mismatches and352
worker checks**, plus all8,192 timed samples validate the full257 IDs.
[Failed prefix](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/odd-prefix-before.csv),
[final outputs](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/differentials.csv).
The historical observed/original and cost pairs precede this extra check and
have no final acceptance or final timing credit. Earlier stack-batched attempts
remain genuine bounds/jump/instruction-limit refusals; no budget or stack
identity guard was waived. [Attempt history](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/attempts.csv).

`groups-cost-final/` repeats the two sessions with the observer and sample plan
absent. It separately boots native Linux on the same L1-capable7.1.8#6 image;
native loads no target graphs. CLOCK_MONOTONIC_RAW brackets ordinary getgroups
syscalls after32 warmups,512 samples per group/phase/arm. Initial native median
is4,140ns for both groups (p99:9,281/4,560ns). Original compiled scalar is6,030ns
(p99:12,770ns); paired is4,050ns (p99:4,360ns). Unlinked medians restore to4,140ns
and restored compiled medians to6,030/4,050ns. These are whole-syscall costs,
including clocks/preemption; all tails/outliers are retained. The paired median
is near native in this run, not evidence of universal zero overhead or a
usefulness win between conflicting applications.
[All distributions](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/cost-distributions.csv),
[8,192 samples](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/cost-samples.csv),
[exact identities](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/identities.csv).

The image adds only three existing low-level native exports to the31-entry
input: _copy_to_user and the existing32/64-bit put_user primitives. Original
contracts stay intact, and no kernel source, KOperation, verifier budget or
semantics changes. The actual compiler/verifier identities and every failed
attempt remain in raw receipts. This is a bounded differential on one immutable
shared object with separate user arrays; mutable competing writers, shared user
arrays, all user-fault interleavings, descriptor transfer, worker/IRQ routing,
physical code reclamation, layout migration and effect rollback are not proved.
Code rollback does not invert completed user copies.

Functional paths remain incomplete: the current-task23-root follow-up produces
18 compilations and two complete admissions, then one missing native entry and
one real cold execution_context refusal. **Zero additional links** result.
The all-refused default batch also issues rollback without history and fails
with−ENOENT; it earns no cohort. Exact prepared/class refusals are retained in
[functional replay](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/functional-current-task-admission.csv).
Pipe remains4/46 linked definitions and the three allocation source units24/305;
no complete-unit success or cost is claimed. getgroups was already linked, so
this PoC adds **zero linked names**; its new contribution is distinct-algorithm
shared-object execution and an actual incompatible-candidate refusal.

## Full pipe closure and zero-link runtime readback

Follow-up after191e9edee uses the shared closure frontend on **all46 original
pipe definitions** in one scoped source/admission run (`pipe-closure/`). It
retains real source callees rather than crossing them as native dependencies.
Compared with the earlier own-body preparation,36→25 compile,6→6 completely
admit and4→4 prepare; **no link gain**. Source failures exposed by the larger
closure are retained, not labeled compiler regressions in a matched same-object
comparison. The exact remaining refusal classes and counts are in the adjacent CSV;
no admitted helper is credited as closing a refused constructor or callback. No whole-unit or new linking
claim follows from the unchanged six complete admissions.
[Every result](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/pipe-closure.csv),
[actual classes](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/pipe-classes.csv).

The default shared batch previously unconditionally rolled back after a fully
refused cut, turning the legitimate absence of history into an outer failure.
Its generated requests now carry an explicit host receipt annotation. The
common reader reconstructs actual transitions: with empty history it requires
−ENOENT; with any recorded history it still requires successful rollback.
Explicit rollbacks remain strict, fabricated success and missing rollback
history after publication still fail, and unknown recovery still blocks work.
Five new host controls and seven existing complete-selection controls pass.

`empty-history-final/` replays the same23 current-task candidates on their
retained33-declaration image, through the common batch/named service. The actual
missing-entry/context/not-verified refusals remain, all four commands retain
empty active sets, both real−ENOENT replies are preserved, and all six native
and compiled workload windows agree. This is **zero links, not activation or
an empty component success**. [Full replies](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/empty-history.csv),
[workloads](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/empty-history-workloads.csv).
The checked whole-image union remains3,568,with271 witnessed entries; this PoC
adds no names or new witnessed function. [Readback](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/headline.csv).

Disk: retired16,040 own pushed raw/build files,513,420,769 logical bytes,
including the old entry-contract raw outputs and inactive four-unit/compiler
intermediates; all active shared-PoC, current image and next pipe inputs remain.
[Exact retired directories](../../archive/experiments/rt-live/distinct-components-20261018-01-data/groups/retirement.csv).
