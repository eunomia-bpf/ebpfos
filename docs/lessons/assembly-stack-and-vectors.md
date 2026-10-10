# Lifting vector code exposed BPF stack limits

Whole-function assembly lifting can model SIMD registers and frame data correctly while creating more stack storage than the BPF backend supports.

## What happened

The [file-assembly history](../history/2026-10-10-p-asm-files-rounds.md) and [inline archive](../history/2026-10-10-p-inline-asm-rounds.md) record SHA-256 RORX gaining IR then hitting stack limits, and constant-table/frame work progressing independently of admission. The [inner-iterator history](../history/2026-10-10-p-planner-rounds.md) records `__zap_vma_range` exceeding the stack limit before mutually exclusive iterator resources shared storage. These are separate observed frame-pressure cases.

On October 4 [0b21cf16](https://github.com/eunomia-bpf/ebpfos/commit/0b21cf16) hit the same backend limit in integer arithmetic: an initially unrolled unsigned DIV64 lift failed BPF code generation at 512 bytes of stack. A private 64-iteration subprogram of 64-bit limb operations bounded the frame; native/lifted arithmetic matched 100,000 seeded inputs in the defined domain (nonzero divisor, high dividend word below divisor). Divide traps were explicitly outside that comparison. The [whole DIV64 report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/p-planner/DIV64.md) records a complete cut moving 886 to 887 objects, admission unchanged at 159: `cputime_adjust` stopped at native lock permission before the new loop was analyzed. Raw `results/p-asm-div64-20261004/{canonical-cut,target-loop}/`. Unrolling trades loop structure for duplicated live temporary storage; keeping the loop preserved tested arithmetic and reduced frame demand but can increase verifier work. No general trap equivalence or workload speed follows. Check final frames and the actual first load failure before crediting arithmetic admission.

## Root cause

Inference: source machine registers and nested temporary resources became simultaneous BPF allocas even when their lifetimes did not overlap. Faithful lifting did not automatically yield admissible frame size.

## Options and trade-offs

Raising the stack budget is forbidden. Blind per-CPU spill storage changes reentrancy, interrupt and ownership behavior. Proving nonoverlapping lifetimes or scalarizing constant/private data can reduce frames without changing source effects, with compiler effort. Splitting into compiled resumable steps needs continuation/context proof and may cost calls. P3/P4/P6 requires real stock limits and measured code quality.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) keeps verifier budgets unchanged; [design Compilation/Execution](../design.md) allows generic transformations and faithful bounded re-entry.

## Notice it early

Measure actual emitted stack size after optimization, not source local size or a word-count estimate. Test nested and interrupted contexts before moving storage.

## Related lessons

[bpf call abi](bpf-call-abi.md), [loop scalar range](loop-scalar-range.md), [configured machine features](configured-machine-features.md).
