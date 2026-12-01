# A dead declaration still created a native data BTF relocation

A source declaration with no reachable IR use can survive in debug/BTF metadata and become a loader dependency. Treating that metadata-only relocation as a live source import adds a false binding requirement.

## What happened

The October 11 [literal-table control and CSV](../../experiments/v-verifier/CONSTANT-INDEX-ARGUMENTS-20261011.md)
retained unused external debug declarations after folding the immutable tables.
Libbpf rejected `VAR second linkage=2`, then loaded without program BTF;
the differential runner correctly refused that changed verification mode.
Ordinary `globaldce,strip-dead-debug-info` removes the dead declarations while
both executable sections remain byte-identical. The final entry and five independently checked
BTF helpers admit and 8,192 separate-native KVM pairs match. Both attempts
remain in `results/v-constant-index-arguments-20261011/raw.tar.gz`.

On 2026-10-05, 8ad2560d inspected 24 missing-variable-BTF first failures in the 784-object original cut. The symbols lacked executable relocations; DCE and the C++ unused-extern pass removed 21. Three retained IR uses until instcombine removed a tautological-assumption load and unreachable/dead constant users were pruned. All 24 reported relocations then disappeared, but two four-vCPU KVM rounds each admitted zero of 24 and exposed later faults/variables/container access. The full cohort was not rerun. Raw: results/u-unused-extern-20261005/ and results/u-unused-extern-2-20261005/. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

The October 13 [unsorted frequency-table prototype](../experiments/proto/archive/loops/cpufreq-unsorted-verified-steps/analysis.md)
hit the same declaration-retention problem during the native host link:
its selected leaf still carried unused hidden kernel externs, and LLD refused
`__tracepoint_amd_pstate_cppc_req2`. Ordinary LLVM `globaldce` removes the
unreferenced declarations before native/BPF code generation. Both original
and observed native LLVM bodies are byte-identical before and after cleanup;
the retained comparison records that directly. Failed setup
`results/proto-cpufreq-unsorted-20261013-01/` never runs KVM. The corrected
`-02/` pair completes 4,536 separate-native comparisons; the loop-cut result
is separate from this pre-guest dependency cleanup. Do not satisfy unused
hidden symbols with substitute definitions or change the selected source.

## Root cause

The October 11 [pointer-loop JIT prototype](../../experiments/proto/archive/loops/pointer-loop-jit/README.md)
reencounters dead constant users with internal fixture allocations. Removing
the old load-only entry did not make its globals' `use_empty()` true: dead
constant expressions retained the old continuation and argument storage.
Raw `results/proto-pointer-loop-jit-20261011/attempt-1/` contains six successful
stock loads followed by executor rc 4 before any test-run. Watermark's map was
2,768 rather than 2,480 bytes; XArray's was 3,736 rather than 3,288. Calling
LLVM `removeDeadConstantUsers()` before selecting unused globals removes only
that obsolete fixture storage. In `final/`, all six source `.text` sections
remain byte-identical, six stock loads pass, and 50,184 separate-native JIT
completion comparisons have zero measured errors. The adjacent attempt/body
CSVs distinguish this setup cleanup from source-loop admission and execution;
no product or verifier rule changes.

The complete unused-extern report locates dead declarations, unreachable uses and a tautological assumption keeping metadata dependencies alive. Inference: declaration retention was confused with reachable source work. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Options and trade-offs

Normal IR optimization followed by removing only declarations without users preserves actual live/volatile accesses with compiler effort. Deleting externs by name or dropping unresolved relocations from ELF can hide real source accesses and is excluded. Keeping every dead declaration is faithful to source text but creates unnecessary load failures. Today's compiled dependency closure must follow actual reachable source operations under stock checking; no performance/admission gain was measured. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Decision and rule location

The C++ lowering removed only proven unused declarations after ordinary IR cleanup; live and volatile negative controls stayed intact. [Design Compilation](../../docs/design.md), [retained local closure](retained-local-closure.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) keep real bodies/dependencies and forbid ELF repair. The false relocation defect was fixed. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Notice it early

Compare executable and BTF/debug relocations, then inspect actual reachable IR users. Keep one live and one volatile negative control while testing dead, unreachable and assumption-only declarations. [Whole dead-extern report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/UNUSED-EXTERNS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8ad2560d).

## Unused initializer graphs after outlining a count region, October 14

The [rwsem count-region prototype/CSVs](../experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/README.md)
removes the full caller from its isolated module, but hidden task/global
initializer graphs remain external roots. They introduce native-link imports
for init_stack, init_top_pgt and scheduling symbols even though the selected
count region has no global access. Checking only use_empty misses references
inside that unused graph. Internalizing definitions in this isolated selected
module, then ordinary global DCE, removes the graph while retaining every
actual region instruction. This is not permission to discard exports or live
source data in a whole-image module.

Raw `results/proto-rwsem-count-20261014-02/` stops before KVM; `-03/` matches
1,152 original count regions and2,304 compiled comparisons, full images and
6,210 pending frames. Fourteen instruction sections/symbolic relocation tables
match before/after cleanup. Raw relocation bytes differ only because symbol
indices are renumbered. No substitute extern or new native binding is added;
full caller preemption/owner effects remain outside this prototype's claim.

## Metadata constants retain initializer users, October 14

The [119-root SC check/CSV](../archive/experiments/sc-static-calls/NATIVE-DESCRIPTOR-READS-20261014.md)
binds scalar-only descriptor reads, but its first candidate recovers no bodies:
saved initializer constants keep ordinary LLVM users on their dependencies.
`use_empty()` therefore misses non-emitted witnesses. `hasZeroLiveUses()`
checks the same liveness without destroying the constants or source evidence.
The corrected complete group recovers65 compilations and one scoped KVM body;
12 initializer controls preserve real reads, retention and opaque assembly.
Binding must precede the final emitted-initializer check. Raw:
`results/sc-native-descriptor-reads-20261014/`; full closure stays WK pending.

## Generic native-entry preparation, October 15

The [generic live framework](../../experiments/rt-live/analysis.md) first pulled
unrelated callbacks, including do_no_restart_syscall, from non-emitted source
initializer witnesses. After actual storage binding, drop available-external
initializers, give those declarations external linkage, internalize only data
emission, and run ordinary global DCE. Keep callable checked global bodies and
all live storage requirements. Remove dead constant users before unused
externs. Live named storage still refuses if it cannot bind to the running
kernel. Anonymous immutable literal bytes are the limited private-constant
case; named source variables do not qualify just because LLVM marks their
addresses unobservable. Raw failures and positive/negative controls are under
`results/rt-live-20261015-01/` and the numbered preflight roots cited there.

The October19 [automatic native scalar descriptions](../archive/experiments/u-imports/automatic-storage-20261019/analysis.md) separates the metadata encoder from executable imports. Removing declaration witnesses before -Os DCE also erases unused extern C types needed by the native encoder. Its metadata-only -O0 capture retains them;that code is never linked,and the scalar allocation/contract checks still decide which VARs qualify. A native description for an unused extern creates0 live imports in the control. The selected registration header must precede fallback source headers:a real32-bit-versus64-bit control catches the wrong search order. All80 reached missing-VAR cases disappear without retaining executable dead dependencies.


## Referenced callback prototypes must survive too

The [October 19 pipe-control cut](../../experiments/rt-live/pipe-conversion-20261019-01-analysis.md)
finds the complementary problem: an extern used only as a callback address has
an executable use but no retained source declaration type. The direct-call-only
Clang witness collector missed it. Collecting actual function references,
including table initializers, retains the declared prototype; the existing pass
removes witnesses before lowering. Annotation exclusions and strict source/ABI
checks remain. Real O0/O2/Os controls preserve executable IR and native code.
Within the same eight-name cut, dependency-first checked source composition plus
this retention gives3→4 complete KVM admissions and1→2 links, with192 actual
callback calls and264 separate-native workload cases. The names were already
counted, so whole-image gain is0. Preserve types for real source uses; do not
retain dead executable dependencies or infer a callback prototype from opaque
pointer registers. Native width conversion also matters: the fixture's initial
assumed overflow refusal was wrong in both native phase-zero guests and is
retained before the corrected native-equal replay.

The [October26 multi-file scheduler module/CSVs](../archive/experiments/rt-linking/scheduler-imports-20261026/analysis.md) repeats the distinction before optimization: a header's external data declaration belongs to another translation unit's definition, so it cannot satisfy that unit's source-storage ownership check. Partial native preparation leaves the declaration at its original name and checks aliases at their actual definitions. A reachable declaration remains an ordinary original-symbol dependency; it is not silently renamed or dropped. A host control keeps that live relocation and retains the full-unit refusal, while the complete twelve-method build checks four original allocations in their owning units.
