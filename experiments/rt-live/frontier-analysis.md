# Scheduler compiler-frontier linking, 2026-10-15

**Functions active together: 110 in the last verified group; zero in the new
cohort. Two copies of a 108-original scheduler subset now load successfully.** The [previous complete 135-original object](entry-callback-analysis.md)
is still the activation baseline. This run prepares WK's newer 178-own-admitted
scheduler roots, rather than replacing the baseline with a smaller claimed
success. The cohorts differ: 57 new roots enter and 14 previous roots, including
13 previously active entries, are absent. Their [complete union](../../archive/experiments/rt-live/frontier-data/cohort-delta.csv)
is not a same-input compiler comparison or an aggregate activation count.

Raw evidence is `results/rt-scheduler-frontier-20261015-07/`. The
[178 requested roots](../../archive/experiments/rt-live/frontier-data/requested.csv),
[missing dependencies](../../archive/experiments/rt-live/frontier-data/missing-dependencies.csv),
[real KVM load refusals](../../archive/experiments/rt-live/frontier-data/load-failures.csv),
[nine initial KVM arms](../../archive/experiments/rt-live/frontier-data/workloads.csv),
[native per-call windows](../../archive/experiments/rt-live/frontier-data/native-per-call.csv),
[33 host controls](../../archive/experiments/rt-live/frontier-data/controls.csv),
[unchecked differentials](../../archive/experiments/rt-live/frontier-data/differential.csv), and
[execution identities](../../archive/experiments/rt-live/frontier-data/identities.csv) keep preparation, native
execution, verifier admission and activation separate.

## Complete linking before publication

The retained source input is WK's
`results/wk-sched-compiler-refresh-20261015T172810Z/sched/admitted-sources.zip`.
All 178 original typed IR units are present. Image relinking preserves complete
allocation layouts, qualifiers and field contracts. Duplicate equal record
views are resolved through their existing named VAR allocation, or consistent
parameter/return endpoints of unchanged native prototypes. Layout equality
alone never picks a duplicate view. Unknown pointee metadata remains zero;
invalid nonzero IDs still refuse.

U's typed-global/per-CPU pass remains enabled before linking: live Linux
storage stays live Linux storage. This run adds no private global substitute,
native scheduler fallback, KOperation, verifier exception or work-budget change.
The library audit now distinguishes the compiler's exact stock checked-loop
branch from native instruction descriptors. Unknown assembly and malformed
marked descriptors still refuse. The C++ regression executable passes all
33 positive/negative controls, including changed layouts/contracts, conflicting
owners/interfaces, unknown assembly and a missing compiled body.

The first complete 178-root object emits, with 860 source-write declarations,
but both resident copies refuse resolution of the missing scheduler body
`set_task_max_allowed_capacity`. This happens before verification or publication.
An own-body verdict is not dependency closure. The generic `--largest-closed`
selection reports seven roots reaching five missing compiled callees, relinks
171 roots, and retains 855 write declarations. No missing inside-scheduler body
is silently supplied by a native boundary call.

That closed library reaches verification, then refuses a per-CPU store in
`account_guest_time`: its argument tags are on a static BTF function, so the
verifier cannot independently check the global argument contract. It proceeds
with the private load fixture and refuses the store's field authority at
332 processed instructions. The complete authority table already contains
that function's matching per-CPU offsets; dropping store checks is not a repair.

## One C body per selected entry

`export-abi --inline-entry MEMBERS` uses the generated selection, preserves
source types, argument annotations, attributes and computations, and uses
LLVM's inliner to emit the original body directly in one C export. Existing
compiled callers change convention at compile time. The private implementation
is removed; this adds no runtime adapter, trust assertion or nonnull fact.
Unsupported conventions refuse. The host Clang fixture checks both the public
export and its existing original caller against 33 native state/return rows.
These host controls are not source-function KVM differentials.

The existing publication-contract pass runs after these exports. Applying
`simplifycfg` afterward had merged the checked-loop continuation blocks and
correctly caused the structural audit to refuse them. The final path uses only
`globaldce,verify` there and preserves all checked-loop gates. The integrated
front end reproduces the manually prepared ELF, full authority table, register
ABI report and entry-site report byte for byte.

The resulting 171-root library has 131 register-compatible roots and 110 live
entry-site candidates. Neither number is verifier admission. The real KVM load
now refuses earlier at a typed runqueue passed into
`_raw_spin_rq_lock_irqsave`, whose emitted global parameter is writable fixed
memory: `arg#0 fixed memory cannot erase typed write authority`. Both copies
stop at 308 processed instructions under the unchanged 1,000,000 limit. No
entry is published and no partial set survives. The next obligation is a
consistent compiler-emitted object contract and load-root input; an actual
runqueue must never be relabeled as a private byte buffer.

## Execution and measurement limits

The native execution image rebuilds only the existing committed L1 entry
substrate against P's common-context image and kernel
`e96d53bd85913f540a76d132d39646061aa1befd`. The retained image build includes
ordinary native Linux linking/BTF generation, not an eBPF whole-image batch.
The first two image-build failures (missing inline headers, then a missing
thin-archive aggregate) are retained. The recovered original aggregate and
frozen header closure allow the third build to boot successfully in KVM.

Each paired arm uses four KVM CPUs and 2 GiB. Every actual clocksource readback
before/after the nine initial arms is `tsc`; no arm reports an Oops or panic.
All three separate native BusyBox controls complete with controller exit zero.
The six compiled/failure arms exit 5 while loading, before the workload/journal
protocol. They do not demonstrate rollback on workload failure. The earlier
110-entry rollback result remains a separate result.

The third native arm retains 17,487 spans across seven functions, with 152,301
later spans omitted by the fixed first-2,048-per-CPU/function windows. Its
per-function CSV reports medians/p99 and all omission/context counters for
every requested root; unavailable compiled cells remain empty. These are
TSC-backed removable observer spans (`bpf_ktime_get_ns`), not raw cycle counts,
complete workload tails, or the isolated cost of a direct entry jump. There
are zero newly checked compiled differentials, not a claim that every function
passed. No zero-overhead conclusion follows from a failed load.

## Automatic live-entry subset and published argument inputs

`--live-entries-only` additionally propagates register-ABI and native text-site
refusals through the same direct-call graph. The generated
[70 refusal records](../../archive/experiments/rt-live/frontier-data/subset-refusals.csv) leave 108 live-entry
roots from the requested 178. This is a preparation subset, not 108 active
functions. Its first KVM load repeats the static `account_guest_time` failure
at 312 processed instructions.

The emitted BTF record is global, but its ELF symbol is hidden. libbpf treats
hidden globals as static verifier subprograms; a C calling convention alone
cannot repair that. The compiler now makes selected C exports visible as well,
including definitions already using C ABI. A new hidden-C host control covers
that exact case. This changes the generic compiled publication surface, not
verifier semantics. The source body and its original annotations remain.

With visible exports the next real KVM refusal moves to
`raw_spin_rq_lock_nested`, again a typed runqueue into fixed byte memory, at
410 processed instructions. The diagnostic caller had predicted a future
nominal object contract even though publication lowering had already emitted
its final byte-memory contract. `batch_driver --published-contracts` disables
that prediction after publication: only explicit typed annotations select
native object producers; ordinary fixed byte-memory parameters keep private
load fixtures. No private fixture is passed to real native execution, and
actual entry binding must still check every caller contract.

Ten host producer controls preserve each original body and distinguish plain
byte-memory, untrusted typed, trusted typed, optional typed and explicit
nonnull byte-memory arguments. The default pre-lowering driver behavior stays
available. These callers remain load-only, and are never real-entry adapters.

The cold binding diagnostic contains all six exact `account_guest_time`
records, including function index 48/type 41519/offset 149416/size 8, but the
old statically linked libbpf's `bpf_prog_load` does not forward the extension.
This is an RT build mismatch, not evidence that U's existing store lowering
needs more authority. Rebuild the ordinary library from the pinned kernel's
libbpf sources and matching BPF UAPI. Its first build incorrectly placed all
kernel UAPI headers ahead of the tool headers and failed; a BPF-header-only
overlay keeps normal tools type definitions and the exact loader ABI.

`ebpfos_field_authority_prepare` now refuses an options object too short for
the extension with `EOPNOTSUPP`, before writing beyond an old libbpf-allocated
object or silently dropping authority. This protects the observed metadata
transport bug. Cold diagnostics report bound records; no check or work is
added to source calls. The previous real-entry reports' claim that all 842
compiler declarations reached the verifier is withdrawn. Their observed
admission, activation, execution, timing and rollback outputs remain actual;
they did not establish this table's transport merely by retaining its input.

## Verified loading step and remaining activation refusal

The matching ordinary libbpf fixes the transport failure with the **unchanged**
108-original ELF and 59-row authority table. Both copies load in KVM, checking
all 108 originals and 17 support globals at **5,902 processed instructions**
under the unchanged 1,000,000 limit. The same six `account_guest_time` writes
now pass independent verification. [Admission extracts](../../archive/experiments/rt-live/frontier-data/admissions.csv),
[59 bound records](../../archive/experiments/rt-live/frontier-data/bound-authority.csv),
[SDK controls](../../archive/experiments/rt-live/frontier-data/sdk-controls.csv),
[follow-up KVM outcomes](../../archive/experiments/rt-live/frontier-data/follow-up-workloads.csv), and
[final identities](../../archive/experiments/rt-live/frontier-data/final-identities.csv) retain the actual result.
The old SDK with the new size check refuses both copies with `EOPNOTSUPP`
before loading; the complete table is never silently dropped again.

The revised cold controller requires a failed preparation to leave no live
journal or active version, rather than assuming one diagnostic errno. All
108 generated single-entry preparation probes return `EOPNOTSUPP`, as does
the complete set; the [cold journal](../../archive/experiments/rt-live/frontier-data/cold-journal.csv) and
[per-function refusals](../../archive/experiments/rt-live/frontier-data/cold-bindings.csv) retain them. No entry
publishes and neither version executes. This is a common L1 program-context
eligibility refusal, not 108 separate differential failures. The loaded ELF
contains only standard helper IDs 153 and 154 (23 and five call sites), both
already listed by the cold entry substrate. Actual translated bytecode is
captured for diagnosis. Private-stack eligibility and post-verification calls
still need attribution before changing that safety check. No helper allowance,
verifier semantics, JIT, budget or kernel source is changed in this step.

The new run therefore has zero compiled real-path timings and zero checked
function differentials. The last verified 110-entry switching/rollback result
stays separate. The latest native arm also completes on actual TSC with no
kernel fault. This loading repair does not establish a quiescent publication,
a drained old call graph, or a zero-overhead route for the new cohort.

Disk retention follows the maintainer's later urgent cleanup instruction:
analysis and CSVs are committed before deleting cited, pushed raw results.
The active build retains only inputs used by the next context-eligibility run;
no additional compressed build archive is created for this step.

Cleanup (2026-10-15): removed 197 cited, pushed RT raw outputs and 40 inactive build outputs (18797961216 allocated bytes); retained the one active 912-MB input tree and uncited results; [exact removed paths/citations](../../archive/experiments/rt-live/frontier-data/cleanup.csv).
