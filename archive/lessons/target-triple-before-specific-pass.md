# The diagnostic’s native triple disabled a BPF-specific pass

A target-specific compiler pass can correctly do nothing when a diagnostic invokes it before selecting the target. Matching a pass list alone does not establish matching compilation behavior.

## What happened

On 2026-10-10 [8a3bd107](https://github.com/eunomia-bpf/ebpfos/commit/8a3bd107) retained a scalar diagnostic whose source unit stayed native until export lowering. The earlier BPF-only table pass skipped it; HUF_selectDecoder still failed at its table offset with 4,096 native and zero eBPF cases. Selecting `-mtriple=bpf` for that pass repaired the BPF path while preserving the native oracle. The body independently admitted and matched 4,096 separate KVM pairs. Raw failure/pass output/execution: `results/v-type-next-20261010.tar.gz`; [driver](../../experiments/v-verifier/run-scalar-differential.py).

The opposite ordering failure appeared on October 5 in the [whole opcode record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/kop-opcodes/STATUS.md). A new x86 source-family guard placed inside matchers saw the module after BPF retargeting, causing seven host failures and a pre-KVM codegen failure. Saving source architecture before retargeting fixed the guard while preserving foreign/unspecified assembly as unbound source operations. Raw failed/final output: `results/q-kop-source-arch-20261005/`. The final ordinary fixture lowered 26 operations, admitted and passed 64 KVM executions; paired canonical form/readiness records remained identical, with zero roots unblocked. Source-ISA matching needs the original triple; BPF-only passes need the destination triple. Removing either guard could apply wrong-machine semantics or alter the native oracle. Keeping both facts at their intended pipeline stage costs small compiler effort and gives no general performance/admission gain. Inspect both source and destination context, rather than moving all target guards to one universal position.

## Root cause

The pass’s target guard saw the native module triple at the wrong pipeline stage. The pass list and source function were the same, but target and order differed.

## Options and trade-offs

Selecting the BPF target before its pass is small orchestration work and keeps the separate native baseline intact. Removing the target guard would let BPF-specific transformations alter the native oracle. Maintaining separate unreviewed recipes risks the same divergence. P2/P4 require actual pass context and faithful comparison; stock semantics remain unchanged and no whole-image gain follows from the diagnostic repair.

## Decision and rule location

The scalar driver sets the target at this boundary. [Design Compilation/P4](../../docs/design.md) owns target-specific lowering and the separate native oracle.

## Notice it early

Record module triple, data layout and pass order at each stage. Confirm the expected IR change before blaming a stock rejection on an ineffective pass.

## Related lessons

[two pipelines](two-pipelines.md), [measurement identity drift](measurement-identity-drift.md), [constant storage address chains](constant-storage-address-chains.md).

The October 12 [copy-count differential/CSV](../../experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md) repeats the opposite-ordering failure: selecting BPF before the x86 source instruction pass leaves REP unbound, and codegen rejects the original `{di}` output constraint. Keep the x86 source triple through instruction lowering, then select BPF for the type/backend stages. Both failed logs and corrected pass results remain compressed; the failed attempt executes no eBPF cases.

The October 13 [buffer-forwarding check/CSV](../../experiments/v-verifier/FORWARDED-BUFFERS-20261013.md) prematurely retargeted its original REP control to BPF before the existing instruction pass's x86 direction-flag analysis. That host preparation reported one unmapped instruction; retaining the x86 source triple until lowering gives one lowered instruction and none unmapped. Compressed preparation notes and final lowering logs remain under `results/v-buffer-forward-20261013/`; no new operation or source instruction was introduced.

The October 13 [container-reader repair/CSV](../../experiments/v-verifier/CONTAINER-READERS-20261013.md)
repeats the native-triple trap in a host source diagnostic: contract descriptions
changed but BPF-only read lowering reported zero loads. The corrected scoped
24-root check selects BPF and drops unrelated image-level assembler labels;
fourteen readers then contain 44 checked reads. The failed retarget attempt's
x86 `ret` assembler diagnostic and both source-check stages are retained in
`results/v-container-readers-20261013/raw.tar.gz`. Only the shared generic family
ran in KVM; source checks are not admission claims.

## Timer-wheel provider stage, 2026-10-13

The [runtime timer-wheel check/CSVs](../archive/experiments/rt-component-runtime/wheel-component-analysis.md)
first supplies a newly extracted native-target source module where the compiled
import checker expects a BPF provider. Host linking refuses `incompatible
compiled target` before KVM in `results/rt-wheel-component-20261013-01/`.
The wheel recipe now supplies the provider after the actual project lowering;
it keeps the importer's target/prototype checks. Earlier time inputs were
already lowered before storage and retain their existing recipe. The corrected
wheel guests and unchanged time regression pass; source/destination contexts
stay separate. This is an artifact-stage repair, not a verifier change.

The October 14 [AVX lookup check/CSV](../../experiments/v-verifier/COMPOUND-BOUNDS-20261014.md) repeats the native-triple omission: BPF-only checked reads stay absent and a later retarget leaves a scalar dereference. Run the existing x86 instruction stage before BPF-specific type recovery, and include the production constant-table pass. Its storage folding also changes the independently verified root's BTF name; use the emitted name in the diagnostic runner. The failed attempts remain under `results/v-compound-bounds-20261014/`; the corrected original Linux differential matches 4,096 pairs.

## Actual allocator entry adapter, 2026-10-14

The [RT allocator entry/CSVs](../archive/experiments/rt-component-runtime/native-entry/allocator-analysis.md)
selects the matching original `pcpu_block_update` and runs the existing MC
lifter before the closed-source ABI/type audit. Its two scalar TZCNT
instructions become LLVM operations, and the lifter selects the BPF target.
Run01 then refuses `incompatible compiled target`: the adapter was still an
x86 module. Compiling that adapter for the provider's actual BPF target fixes
the stage mismatch while retaining complete source-layout and calling-ABI
checks. The rest of the retained project pipeline remains unchanged. No new
KOperation or original-body rewrite is introduced. Run04 admits and switches
the actual typed kernel entry, with 64 native-state replay matches in separate
KVM; three earlier failures remain raw. This does not credit a WK compiler
admission gain for a body WK already admits.

The October 15 [timestamp runtime step/CSVs](../archive/experiments/rt-component-runtime/native-entry/timestamp-analysis.md) repeats the provider/adapter mismatch. Run01 lowers the original function's empty inline assembly, selecting BPF, but leaves its adapter native; checked linking refuses `incompatible compiled target` before KVM. Apply the existing instruction/target stage to the adapter as well, as in the address-fault recipe. No target/prototype guard is removed. Both actual timestamp roots then admit at 5,683/5,681 instructions; later workload failures are separate from admission. Raw `results/rt-busybox-timestamp-20261015-{01,03}/` retains both stages.

## An emitted instruction retargeted only the provider, October 15

The [pending-signal preparation/CSVs](../archive/experiments/rt-component-runtime/native-entry/pending-analysis.md) reaches incompatible compiled target after preserving the original byte atomic. The provider has taken the existing BPF instruction lowering while its adapter still has an x86 target. Apply the existing adapter lowering before import binding, retaining the target compatibility check. Both target descriptions and the failed preparation remain raw; no ABI mismatch is ignored.

The static-field CO-RE compiler repeats the target-pipeline obligation in
`results/v-l5-core/prepare.log`: valid preserve-struct-access intrinsics added
after frontend optimization reach llc without upstream BPF lowering and fail
instruction selection. Constructing the BPF target machine and running its
upstream O0 module pipeline emits the ordinary `btf_ama` relocation constants.
They are compiler pseudo globals, not native allocations. The native storage
binder recognizes that role; libbpf relocates the resulting object against
live module BTF in `results/v-l5-core/guest02`. The ordered builder's added-field
path also executes in `results/v-l5-core/side-guest`.
