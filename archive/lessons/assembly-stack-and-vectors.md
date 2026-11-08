# Lifting vector code exposed BPF stack limits

Whole-function assembly lifting can model SIMD registers and frame data correctly while creating more stack storage than the BPF backend supports.

The [October 30 native-sequence comparison](../../experiments/p-compiler/c6/analysis.md)
exposes a separate frame-address trap. An aligned local frame can use a different
hardware base from native RBP. Embedding the virtual BPF frame register in native
bytes then reaches an actual JIT rejection. Native RBP bindings use the existing
incoming-frame alias; ordinary LLVM instructions materialize aligned local
addresses into allocated GPRs. Those addresses must stay live until output
captures finish. Protecting every ordinary output instead caused register
pressure in unit controls; the final pre-allocation rule applies to aligned
frames. Focused units and real KVM comparisons pass with local memory, vector
outputs, an R12 clobber and both asm-goto paths. Failed and corrected runs are
retained in the report and its `register-results.csv`.

The [November 1 production-packaged frame follow-up](../../experiments/p-compiler/native-transfer-frame/analysis.md)
shows why the raw untyped fixture is insufficient. Native49 realigns native
frames even when source locals have alignment two or eight. Materializing those
addresses fixes the startup descriptor mismatch, but separate transfer cells
then exhaust registers in fixed high-byte assembly. One aligned allocation for
the existing cells shares their address carrier; high-byte memory operations
also require a legacy address register to avoid an unencodable REX prefix.

The first encodable candidate passes host emission but faults in real KVM:
its first result reload overwrites RDI while later reloads still use RDI as
their address. LLVM's removable KILL meta-instruction does not preserve this
required interference, even with output dependencies. A compiler-only liveness
pseudo that survives allocation and emits no bytes keeps the address separate
through every capture. The existing packaged unit catches the overlap, and
the final native/JIT KVM pair both return 246. This qualifies the focused
mechanism, not the pending full-rung boot. The report preserves failed and
passing producers and execution separately.

That producer's first complete export attempt exposed a
[BTF boundary regression](../../experiments/p-compiler/native-line-info/analysis.md):
the zero-byte liveness pseudo still received a line record, duplicating the
next real instruction's offset. Both verified and trusted loads rejected -22
before instruction verification. The upstream BTF emitter now skips zero-size
non-inline-assembly instructions while retaining the marker for allocation.
A small branching C fixture catches the original duplicate; the exact failing
body has unchanged executable bytes and passes real Native49 load/export with
the repaired emitter. Full-rung boot remains a separate pending check.

The same report's explicit `alignstack` control shows that the native frame
contract already supplies its alignment in the normal prologue. The JIT must
retain rejection when the contract is missing, while accepting the fulfilled
requirement. The shared LLVM body matches native in the rebuilt KVM guest;
the existing raw consumer confirms the missing-contract rejection. The first
fixture's missing retained debug argument name instead failed BTF loading,
before JIT emission, and supplies no evidence about stack alignment. The raw
outputs and [stack-results.csv](../../experiments/p-compiler/c6/stack-results.csv)
keep those outcomes distinct.

## What happened

The [file-assembly history](../history/2026-10-10-p-asm-files-rounds.md) and [inline archive](../history/2026-10-10-p-inline-asm-rounds.md) record SHA-256 RORX gaining IR then hitting stack limits, and constant-table/frame work progressing independently of admission. The [inner-iterator history](../history/2026-10-10-p-planner-rounds.md) records `__zap_vma_range` exceeding the stack limit before mutually exclusive iterator resources shared storage. These are separate observed frame-pressure cases.

On October 4 [0b21cf16](https://github.com/eunomia-bpf/ebpfos/commit/0b21cf16) hit the same backend limit in integer arithmetic: an initially unrolled unsigned DIV64 lift failed BPF code generation at 512 bytes of stack. A private 64-iteration subprogram of 64-bit limb operations bounded the frame; native/lifted arithmetic matched 100,000 seeded inputs in the defined domain (nonzero divisor, high dividend word below divisor). Divide traps were explicitly outside that comparison. The [whole DIV64 report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/DIV64.md) records a complete cut moving 886 to 887 objects, admission unchanged at 159: `cputime_adjust` stopped at native lock permission before the new loop was analyzed. Raw `results/p-asm-div64-20261004/{canonical-cut,target-loop}/`. Unrolling trades loop structure for duplicated live temporary storage; keeping the loop preserved tested arithmetic and reduced frame demand but can increase verifier work. No general trap equivalence or workload speed follows. Check final frames and the actual first load failure before crediting arithmetic admission.

## Root cause

Inference: source machine registers and nested temporary resources became simultaneous BPF allocas even when their lifetimes did not overlap. Faithful lifting did not automatically yield admissible frame size.

The [October 10 packed-state check/CSV](../../experiments/p-asm-files/vector-phis-20261010.csv), raw `results/p-vector-phis-20261010.tar.gz` (expanded `results/p-vector-phis-20261010/`), isolates another cause. LLVM 18.1.3 gives the observed i32 spills eight-byte alignment. Pairing adjacent SIMD dwords in i64 SSA slots changes BLAKE2s AVX512 from 78 spill slots/codegen failure to 57 slots/a 456-byte frame, without changing its MC instruction computations. Its scoped stock KVM load then rejects nullable-pointer arithmetic; compilation alone establishes no admission. SHA RORX instead grows 64→66 spills and still exceeds the unchanged stack limit. Four other compiled vector bodies remain compiled but grow by 4–70 instructions. Representation changes require actual post-allocation frames and scoped regression checks; fewer source slots do not guarantee fewer machine spills. One loop-carried vector family matches 1,024 separate native/BPF KVM pairs and stock admission, covering aliases, upper-lane clearing and guards; three host controls cover SSE/AVX unknown lanes and bounded EVEX mathematics. This does not execute the original crypto bodies or prove all SIMD opcodes.

## Options and trade-offs

The [subsequent vector-pressure CSV](../../experiments/p-asm-files/vector-pressure-20261010.csv), raw `results/p-vector-pressure-20261010.tar.gz` (expanded `results/p-vector-pressure-20261010/`), tests two narrower representation changes on the same LLVM 18.1.3/WK `110731` pipeline. Direct packed qword XOR/OR increases SHA RORX's pre-frame spill slots from 66 to 78; paired SIMD memory reads/writes increase them to 72. Both still fail code generation at the unchanged 512-byte limit. Each all-120 MC run preserves 29 definitions, 47 aliases and 44 unavailable bodies, but that says nothing about backend admission. Both trials are withheld; no stock load or execution is claimed. Bitwise equivalence and fewer IR operations do not establish a smaller allocated frame. Inspect the actual backend result before publishing such a rule.

The [2026-10-10 withheld-trial publication](https://github.com/eunomia-bpf/ebpfos/commit/bf10d9595d97d3c7ea78448e06e64bd1f69a6e57)
keeps both candidate headers and binaries with their pre-frame MIR and failed
setup attempts. Inference: the different SIMD representation changed register
allocation pressure, rather than reducing the frame merely by reducing IR
operations; no detailed allocator cause is proved. The CSV distinguishes
240 assembly-body rows from the three spill measurements and the single
scoped no-gain outcome. The eight historical CALL owners still lack usable
register-ABI user-copy bodies, so more spill probes cannot supply those missing
source contracts. These are two failed host candidates, not shipped rules or
two new stock-verifier rejections.

The [WK assembly extract](../../experiments/p-asm-files/wk-assembly-132432.csv) also reads the retained baseline pre-frame MIR in `results/p-shuffle-pressure-20261010.tar.gz`: SHA RORX keeps a 536-byte `native.local.frame` allocation plus three 32-byte shuffle arrays before register spills. The source reserves 512 bytes for two blocks' round words and 24 bytes for saved pointers. That surviving allocation alone exceeds 512 bytes; reducing spill counts cannot make this representation fit. Inspect live allocation sizes before choosing a register-allocation trial. This is host compiler evidence, with no new execution claim or proof that a different representation must fail.

Raising the stack budget is forbidden. Blind per-CPU spill storage changes reentrancy, interrupt and ownership behavior. Proving nonoverlapping lifetimes or scalarizing constant/private data can reduce frames without changing source effects, with compiler effort. Splitting into compiled resumable steps needs continuation/context proof and may cost calls. P3/P4/P6 requires real stock limits and measured code quality.

The 2026-10-10 [c2dc96b96 shuffle trial](https://github.com/eunomia-bpf/ebpfos/commit/c2dc96b96) supplies a further measured counterexample to predicting frames from IR shape. Shared shuffle outlining increases SHA RORX's pre-frame spill slots from 66 to 106; constant-mask byte selection/BSWAP trials give 97/95. Scheduling checks give 65–67 and still fail code generation. All four all-120 MC inventories retain 29 definitions/47 aliases/44 unavailable bodies, but none supplies a stock load, execution or retained rule. Arguments and architectural unknowns stay overdefined during constant solving; native branches are not rewritten. [Trial CSV](../../experiments/p-asm-files/shuffle-pressure-20261010.csv), raw `results/p-shuffle-pressure-20261010.tar.gz`. Outlining may reduce repeated IR while increasing live transfers/spills; that explanation is an inference, not an isolated register-allocator diagnosis. Keeping the trials withheld fits [Design P3/P4/P6](../../docs/design.md) without enlarging frames, hiding failures or relocating storage into an unproved per-CPU scheme. The separate [builder-lifetime](irbuilder-insertion-point-erased-by-rewrite.md) and [host-container capacity](smallvector-large-record-needs-explicit-capacity.md) repairs do not repair the backend limit.

## Decision and rule location

The [SHA-NI pressure CSV](../../experiments/p-asm-files/sha-inline-pressure-20261010.csv),
raw `results/p-sha-inline-20261010.tar.gz`, isolates two further withheld
representations on the actual caller-qualified SHA-NI body with LLVM 18.1.3
and frozen WK `132432` stages. Inlining its local MC computation helper
removes a 40-byte packet but increases spill slots 59→150. Scalarizing its
proved, initialized indexed 128-byte frame into bounded i64 cells removes
that allocation but increases spills 59→428. Both still fail the unchanged
512-byte backend limit. Source allocation removal can lengthen simultaneous
SSA lifetimes; that causal explanation is an inference, while the retained
MIR supplies the measured spill counts. Neither trial is a product rule,
stock-verifier rejection or executed differential test. Do not repeat stack
representation probes merely because an IR allocation disappears.

The earlier [helper-inlining snapshot](../history/data/p-sha-inline-20261010.md)
and its [pre-frame objects](../history/data/p-sha-inline-20261010.pre-frame-objects.csv)
describe preparation for this same diagnostic, not a second execution. Pre-frame
local allocations and spill objects are not a final allocated frame. The
[completed 2026-10-10 assessment](https://github.com/eunomia-bpf/ebpfos/commit/a9c82cda3401c835f2ed0d01d82db978c7b63f10)
keeps both candidates withheld and retains failed setup attempts. Actual source
frame bounds must be discharged before scalarizing storage; eliminating an
allocation alone proves neither improved backend allocation nor preserved
effects for arbitrary entries. The [caller/PHI-bound lesson](assembly-frame-bounds-need-path-and-phi-correlations.md)
owns that distinct proof obligation. Core exception and per-CPU binding stops
in the adjacent pressure CSV remain independent; more spill probes do not
supply their missing source contracts or a memory-model permission.

These historical trials used their then-current budgets. Current budget approvals
are recorded in [AGENTS.md](../../AGENTS.md).

The [private-frame column trial/CSV](../../experiments/p-asm-files/private-frame-columns-20261010.csv),
raw `results/p-private-frame-columns-20261010.tar.gz`, partitions the same
SHA-RORX partial MC unit with temporary C++ IR transformations and LLVM
forwarding under frozen WK `162136` stages. Native private storage falls
536→256 bytes; pre-layout storage falls 1,148→868 bytes, while spill slots
rise 66→68 and spill storage stays 516 bytes. Both arms still fail the
unchanged 512-byte backend limit. These are pre-layout objects, not final
allocated frames. Structural compaction therefore removes real allocation
bytes without establishing compilation or admission; the candidate is
withheld. [Analysis](../../experiments/p-asm-files/BATCH.md) retains the failed
setup command and reports no stock load or differential execution. Further
representation trials need a reason to expect that remaining storage will fit.

## Notice it early

Measure actual emitted stack size after optimization, not source local size or a word-count estimate. Test nested and interrupted contexts before moving storage.

## Related lessons

[bpf call abi](bpf-call-abi.md), [loop scalar range](loop-scalar-range.md), [configured machine features](configured-machine-features.md), [caller/PHI frame bounds](assembly-frame-bounds-need-path-and-phi-correlations.md).

The [private-frame column trial](../history/data/p-private-frame-columns-20261010.md) reduces selected SHA RORX source storage while both frozen compiler arms still fail the stock-sized backend frame limit. Its pre-layout objects and spill counts are host diagnostics, not final admitted stack sizes or execution. Partitioning private storage can expose words for optimization but leaves register pressure and spills; a smaller source allocation alone does not establish successful BPF code generation. The trial retains no product rule or KVM result and does not use the diagnostic's suggestion to raise the stack budget.
