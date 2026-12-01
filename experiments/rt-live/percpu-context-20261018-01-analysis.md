# All11 per-CPU context refusals now link in place

Raw: `results/rt-percpu-context-20261018-01/`.

All11 callers that previously stopped at per-CPU instruction registration now
link through the shared named interface. The complete scoped request links37
functions together,then unlinks and rolls back37→0→37→0. There are185 decoded
entry-byte checks with exact native-byte restoration. Five replacement workload
windows match the separate native boot byte for byte. The removable observer
records178 compiled kernel_fpu_end calls and two fpu__init_cpu_xstate calls,
through Linux's existing callers during ordinary BusyBox and CPU hotplug work.
The frozen whole-image union grows3,447→3,458 linked and261→263 witnessed.
These are unions of scoped cohorts,not3,458 simultaneously active functions.
[All functions](../../archive/experiments/rt-live/percpu-context-20261018-01-data/live/functions.csv),
[changes](../../archive/experiments/rt-live/percpu-context-20261018-01-data/before-after.csv),
[commands](../../archive/experiments/rt-live/percpu-context-20261018-01-data/live/named-commands.csv),
[entry bytes](../../archive/experiments/rt-live/percpu-context-20261018-01-data/live/entry-bytes.csv),
[workload hashes](../../archive/experiments/rt-live/percpu-context-20261018-01-data/live/named-workload.csv),
[headline](../../archive/experiments/rt-live/percpu-context-20261018-01-data/headline.csv).

Kernel `2864fceda`,parent `7e69f172f`,changes only cold registration filters.
Reads and arithmetic already use ebpfos_non_sleepable_component. Store,CMPXCHG,
XADD and memory-XCHG duplicated a raw-tracepoint-only restriction. The generic
repair makes those four existing families use the same predicate:non-sleepable
component raw tracepoints or component TRACING/BPF_TRACE_REPLACE. Original
syscall handling and neutrality for unrelated shared-hook IDs remain. Ordinary
observers,sleepable programs,other tracing attachments,null programs and absent
component metadata stay refused. It adds no instruction,proof,verifier analysis,
budget,interpreter,JIT,code cache or ordinary-call work. Ten controls include the
actual predicate;four configured kernel translation units compile.
[Context controls](../../archive/experiments/rt-live/percpu-context-20261018-01-data/context-controls.csv),
[configured builds](../../archive/experiments/rt-live/percpu-context-20261018-01-data/kernel-builds.csv).

The common `tools/rt.py image` command rebuilds the landed substrate and its
native header dependency closure,using the same31 existing native declarations
as the preceding image. All31 linked-ELF registration pairs resolve,and the boot
reports registration=0/replacement=0. This is a native-image build,not a
whole-image eBPF batch. Retarget the original61-name cut from its original BTF,
compile and verify again against the new executable image,and offer all45
emitted entries at the next shared switch point. There are54 compilations and
52 complete source admissions. The admitted name set is unchanged:zero source
admission gains or losses. No earlier receipt or image-local ID is reused to
approve a replacement load.
[Actual registry](../../archive/experiments/rt-live/percpu-context-20261018-01-data/native-registry.csv),
[identities](../../archive/experiments/rt-live/percpu-context-20261018-01-data/identities.csv),
[source comparison](../../archive/experiments/rt-live/percpu-context-20261018-01-data/admission-comparison.csv).

Three real KVM boots run:one source-admission guest and the separate native/
replacement pair through `tools/rt.py batch --interface named --guest-jobs 2`.
The runtime guests use4 GiB each,matching source admission's setting;the earlier
runtime run used2 GiB. This is not a matched timing comparison. The existing
`--sample-new --sample-size 16 --count-only` mode samples the prepared cut across
modules automatically. Thirteen linked functions attach observers:two have180
calls total and11 record zero. Twenty-four linked functions remain unobserved.
Every function's differential-equivalence and per-call median/tail fields stay
unmeasured;the joint native workload comparison is a bounded differential,
not a proof for each function or all shared-state interleavings.
[Attachments](../../archive/experiments/rt-live/percpu-context-20261018-01-data/live/sample-attachments.csv),
[counts](../../archive/experiments/rt-live/percpu-context-20261018-01-data/live/call-counts.csv),
[per-CPU witnesses](../../archive/experiments/rt-live/percpu-context-20261018-01-data/positive-cpu-counts.csv),
[checked readback](../../archive/experiments/rt-live/percpu-context-20261018-01-data/live/readback.csv).

All61 outcomes are retained. There are24 refusals:seven native patch sites,
seven instruction registrations,five task_struct layout mismatches,two missing
image bindings,one pointer-store authority failure,one per-CPU pointer-bounds
failure,and one cold entry-contract refusal(-91). The latter has no finer
acknowledged diagnostic;its successful verifier transcript does not explain a
later cold-link refusal. The remaining instruction errors are six core callers
of INVLPG/CPUID/RDSEED/RDTSCP/reload-CR3 and one faulting-load caller(is_endbr).
No pointer-result ABI,authority,bounds,context or layout check is weakened to
admit a refused name.
[All outcomes](../../archive/experiments/rt-live/percpu-context-20261018-01-data/outcomes.csv),
[classes](../../archive/experiments/rt-live/percpu-context-20261018-01-data/refusal-classes.csv),
[resolved instruction IDs](../../archive/experiments/rt-live/percpu-context-20261018-01-data/instruction-refusal-names.csv).

The independent pair's guest staging,boot,execution and export takes34.426s:
about1,150 unique new links/hour within that stage only. The measured updated
image-build-through-checked-readback interval is911.385s(15.19min),43.45 unique
new links/hour. It includes image construction,source compilation/admission,
preparation and both guests;it excludes prior diagnosis and implementation.
Neither number is a sustained workstream rate or per-call timing. All current-image
loads and cold checks remain;the whole-workload differential is shared at each
switch point rather than running a separate guest for every function.
[Guest stage](../../archive/experiments/rt-live/percpu-context-20261018-01-data/throughput.csv),
[integration stage](../../archive/experiments/rt-live/percpu-context-20261018-01-data/integration-throughput.csv).

Static inspection of the most frequently observed new body(kernel_fpu_end)
retains the actual exported JIT bytes and linked native-image disassembly as
CSV. Its native body is36 bytes/10 static instructions;the JIT body is67 bytes/
19 static instructions. Both perform the GS byte store,read the IRQ flag and
reach the same __local_bh_enable_ip address. Remaining additions come from BPF
entry slots/frame/CET,materializing the per-CPU base,store-result bookkeeping,
mask/test lowering,an explicit boundary argument,and a call/epilogue instead
of the native tail jump. The original native entry's direct jump is separate
from these body counts. This inspection does not include the entire caller
path or removable observer overhead,and establishes no nanosecond cost. The
registration repair removes none of these pre-existing emitted-code additions;
it is not a zero-overhead claim or a new timing study.
[Machine code](../../archive/experiments/rt-live/percpu-context-20261018-01-data/peak-machine-code.csv),
[summary](../../archive/experiments/rt-live/percpu-context-20261018-01-data/peak-machine-summary.csv),
[origins](../../archive/experiments/rt-live/percpu-context-20261018-01-data/peak-extra-origins.csv).

The37 functions share the existing native state and layout. Publication retains
the existing per-function quiescence and journals;one request and37 resident
entries do not imply an atomic37-entry commit. Rollback restores code bindings,
not application effects. No new per-process compatibility,two different stateful
algorithms,layout migration or usefulness win is established. PoCs5/6 remain
unaccepted with their timeboxes closed. Missing native entries remain separately
reported through their static caller connections,without own-entry or inlined
execution credit.

The positive counts span three CPUs:kernel_fpu_end has166 calls onCPU0,two
onCPU2 and ten onCPU3;fpu__init_cpu_xstate has two onCPU3. These counters
establish execution on those CPUs,not overlapping calls or arbitrary
interleaving compatibility. The two CPU3 initialization calls are consistent
with the two compiled hotplug windows.

The shared coverage reader confirms3,458 linked/263 witnessed,scheduler299/74,
VFS198/27 andBusyBox168/143. The fixed historical gap now retains670 entry
checks,337 missing native entries and229 runtime refusals;the original frozen
1,735-offer outcomes remain unchanged. The11 new names are grouped by their
source module separately from those whole-image scope intersections.
[Current union](../../archive/experiments/rt-live/percpu-context-20261018-01-data/current-union.csv),
[new modules](../../archive/experiments/rt-live/percpu-context-20261018-01-data/new-links-by-module.csv),
[historical gap](../../archive/experiments/rt-live/percpu-context-20261018-01-data/historical-gap-current-classes.csv),
[remaining reasons](../../archive/experiments/rt-live/percpu-context-20261018-01-data/historical-gap-current-reasons.csv).

The source command's run handoff exposed a separate orchestration gap:it invoked
the selected compatibility wrapper,did not forward admission memory,and passed
only the52 entry-phase rows to runtime. Nine earlier compiler/verifier stops
were absent from that catalog. The generic fix delegates directly to the shared
`tools/rt.py batch` entry,forwards --memory-mib to both runtime guests,and retains
all61 selected names in the named catalog. The final runtime count comes from
the checked acknowledgement summary rather than admitted/emitted labels.
An initial host control reproduces the stale handoff;nine handoff/source controls
pass after the repair. These host controls establish no execution.
[Host controls](../../archive/experiments/rt-live/percpu-context-20261018-01-data/framework/host-controls.csv),
[handoff](../../archive/experiments/rt-live/percpu-context-20261018-01-data/framework/handoff.csv).

A real `tools/rt.py source --from-phase run --through run` resumes the current
image's retained triples and exercises the repaired handoff in another separate
native/replacement KVM pair. Every emitted object is reloaded and verified in the
running image. Both guests use4 GiB;all61 catalog names retain outcomes. The
command reports61 selected,54 compiled,52 admitted,and37 actually linked,with
native differential true and cost unmeasured. It again validates37→0→37→0,
185 entry-byte checks and six native-equal workload windows. This is repeated
validation of the same37 names,with zero new link credit. Neither compatibility
runner code nor per-function adapters are added.
[Source summary](../../archive/experiments/rt-live/percpu-context-20261018-01-data/framework/source-summary.csv),
[all outcomes](../../archive/experiments/rt-live/percpu-context-20261018-01-data/framework/outcomes.csv),
[checked readback](../../archive/experiments/rt-live/percpu-context-20261018-01-data/framework/live/readback.csv),
[repeat headline](../../archive/experiments/rt-live/percpu-context-20261018-01-data/framework/headline.csv).

The handoff repair and its second KVM pair are pushed in `6e9bac43c`;the
committed source bytes match the source used for that run. A compact-only
post-publication readback passes both37-entry cohorts. The latest shared union
is3,462 linked/264 witnessed,including four concurrent additions and one
additional witness beyond this step's3,458/263 snapshot;RT's increment remains
11 links/two witnessed. This is a union of scoped runs,not simultaneous whole-
image activation. [Readback](../../archive/experiments/rt-live/percpu-context-20261018-01-data/post-publication-readback.csv),
[scopes](../../archive/experiments/rt-live/percpu-context-20261018-01-data/post-publication-scopes.csv),
[source comparison](../../archive/experiments/rt-live/percpu-context-20261018-01-data/source-handoff-committed-readback.csv).

After both execution analyses and extracts were pushed,retired the completed
RT build(15,149 files,817,793,339 logical bytes)and raw result tree(4,775 files,
34,075,252 logical bytes);own RT build roots now0. Allocated path totals are
recorded separately and do not claim net freed disk space. No active command
named either tree as an input. Five current native-image/configuration inputs
remain in the canonical input directory;the preceding canonical source IR and
manifest are reused without copying. No new execution is claimed after raw
retirement. [Removed](../../archive/experiments/rt-live/percpu-context-20261018-01-data/retirement.csv),
[remaining inputs](../../archive/experiments/rt-live/percpu-context-20261018-01-data/retained-inputs.csv),
[retirement readback](../../archive/experiments/rt-live/percpu-context-20261018-01-data/retirement-readback.csv).
