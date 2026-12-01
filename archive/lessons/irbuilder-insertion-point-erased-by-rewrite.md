# A rewrite erased the IRBuilder's insertion point

A compiler rewrite can retain a valid list of results while leaving its builder positioned at an instruction it has already deleted. The next insertion then uses dead compiler state before any BPF program can be emitted. The October shuffle experiment exposes this independently of the older saved-user/PHI problem. [Trial CSV](../../experiments/p-asm-files/shuffle-pressure-20261010.csv).

## What happened

On 2026-10-10 [c2dc96b96](https://github.com/eunomia-bpf/ebpfos/commit/c2dc96b96) published a withheld MC shuffle trial on LLVM 18.1.3. `results/p-shuffle-pressure-20261010.tar.gz:diagnostics/erased-anchor-crash.log` records `VectorState::specializeConstantShuffles` crashing in `Instruction::insertBefore` after constant solving for `sha256_transform_rorx`. The [CSV's IRBuilder-anchor row](../../experiments/p-asm-files/shuffle-pressure-20261010.csv) attributes it to the first result load being erased while the builder retained that insertion point. A fresh builder at each still-live result repaired the trial. The corrected all-120 MC batch retained 29 definitions, 47 aliases and 44 unavailable bodies; SHA still exceeded the backend stack limit. No product rule, stock load or execution followed. [Producer scope](../../experiments/p-asm-files/BATCH.md), [recovered archive analysis](../history/data/p-shuffle-pressure-20261010.tar.gz.md).

## Root cause

The builder's insertion position has an instruction lifetime, separately from the lifetime of the values being replaced. The retained stack trace establishes the actual crash; the producer's diagnosis identifies the stale anchor. **Inference:** snapshotting replacement inputs alone cannot preserve an iterator into erased IR. Constant-mask proofs also need collecting before the rewrite deletes blocks or queries tracked values again. [Producer diagnosis and failed trial](../../experiments/p-asm-files/shuffle-pressure-20261010.csv).

## Options and trade-offs

Rebuilding the builder at each live result is a small compiler-side repair and keeps replacement instructions at their intended source position. Keeping every old load until all insertions finish is another possible ordering, but increases cleanup effort and requires proving that no later query depends on already-replaced values. A stable surviving insertion anchor could work with an explicit dominance/order argument. These alternatives are inferred, unmeasured options. Dropping result computations would change Linux semantics; moving them to arbitrary blocks could change dominance or effects. None of these host choices changes stock verification or adds runtime instructions by itself. They fit [Design P2/P4 Compilation](../../docs/design.md), but repairing the crash does not demonstrate better code quality or admission.

## Decision and rule location

The retained private trial uses a new builder for each live result and gathers proofs before destructive mutation. The [shuffle report/CSV](../../experiments/p-asm-files/BATCH.md) owns this repair; the optimization remains withheld, so no current product lowering is asserted. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failure and execution reporting.

## Notice it early

The [November 1 native-transfer frame repair](../../experiments/p-compiler/native-transfer-frame/analysis.md)
repeats this trap while consolidating compiler-owned allocas. The builder
inserts replacement addresses before the first old alloca; erasing that anchor
inside the same loop makes the next insertion crash in `Instruction::insertBefore`.
Creating every replacement address before erasing any old allocation repairs
the traversal. The original stack trace remains in
`results/asm/native-local-base-transfer-crash.log`. The corrected backend's
focused host and real KVM checks pass; they do not establish full-rung boot.

Before erasing an instruction, inspect builders and saved iterators that still name it. Exercise more than one result replacement and run LLVM IR verification after the mutation; preserve a crash separately from the later backend rejection. The all-120 MC inventory is a regression observation, not proof of every replacement's semantics. [Retained failures and corrected candidates](../../experiments/p-asm-files/shuffle-pressure-20261010.csv).

## Related lessons

[Erased saved users](llvm-rewrite-erased-saved-users.md), [self-use from dominance](dominance-self-use-control.md), [vector stack pressure](assembly-stack-and-vectors.md), [explicit SmallVector capacity](smallvector-large-record-needs-explicit-capacity.md).

## October 11 GS address-choice recurrence

Splitting a block at a live insertion anchor also changes its owning block.
The initial source-selected GS read stalled `p-x86-lower` on canonical
`__cyc2ns_read`; U terminated that process. The saved per-block end iterator
no longer matched the moved instruction's block. Process block-splitting
rewrites through the existing snapshot of source calls, and reset the builder
to the surviving source instruction after the split. The corrected two clock
bodies pass LLVM checks and compile; both still reject unbounded sequence
retry loops in KVM. The independent source family matches 1,024 native records.
[Analysis and CSVs](../archive/experiments/u-imports/percpu-read-choices-20261011.md)
cite `results/u-percpu-read-choices-20261011/final/preliminary-selector-traversal.tar.gz`
and the final compressed compiler/guest logs. This repairs compiler traversal,
not loop admission or pointer validity.

## GS exchange-add source-choice recurrence, 2026-10-11

The first two-address XADD control stalled the per-block traversal after its helper split the block; opt was terminated with SIGTERM. Moving this block-splitting rewrite into the existing source-call snapshot passes all eight host controls with LLVM verification, including two emitted source alternatives. The executed global matches 1,024 native records. [Analysis and CSVs](../archive/experiments/u-imports/percpu-xadd-20261011.md) retain the compressed failed and repaired logs under `results/u-percpu-xadd-20261011/`.

The [October15 finite CPU-cache compare group](../archive/experiments/u-imports/cpu-compare-choices-20261015/analysis.md)
recurs in the remaining instruction traversal: a new exact-offset dispatch
splits a block, and the block-local early-increment iterator stalls. The owned
candidate process was terminated before KVM. That traversal now snapshots
tracking handles per function, so moved instructions keep their identity and
erased/replaced instructions are followed safely. Both original cache bodies
compile and all52 host controls pass; both KVM loads still refuse their input
contracts (one typed pointer store, one fixed-memory writer interface).
Compilation repair supplies no new pointer fact or admission gain. The raw
interruption and final complete checks remain compressed under
`results/u-cpu-pointer-compare-20261015/`.
