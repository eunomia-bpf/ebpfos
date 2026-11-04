# Loop state consumed preserved registers before all inputs fit

Counting source inputs does not predict register pressure across a call. Loop-carried values and retained addresses occupy BPF’s preserved registers too, even without source local arrays.

## What happened

On 2026-10-10 [ed0c0215](https://github.com/eunomia-bpf/ebpfos/commit/ed0c0215) ran ten small called/inline arithmetic controls on canonical stock `2d3e88d9f` in one-vCPU KVM, Clang/LLVM 18.1.3, BPF v3 O2. At 0/2/4/8/16 live inputs, called bodies used 0/0/16/48/120 BPF stack bytes. Four inputs already spilled two values; sixteen inputs used fifteen slots, including the running sum. All 1,010 timed sums matched the native arithmetic oracle. Raw: `results/proto-call-live-values-shared-20261010/`; [the report](../../experiments/proto/archive/performance/call-live-values/README.md) retains exact JIT bytes, stack metadata and paired hardware cycles. The opaque caller knew no callee effects before optimization; this was not a kernel-source component measurement.

## Root cause

The loop index and sum occupied two of four preserved registers. At sixteen inputs, a retained input address occupied another and LLVM spilled the sum. Emitted private-stack mode also differed from the smaller cases.

## Options and trade-offs

Keeping direct boundaries avoids code expansion but can add spills. Inlining removes the boundary and exposes effects at code-size/compiler-effort cost; recovering real callee effects without inlining needs its own control. Blindly splitting blocks by input count misses these costs. P2/P3/P6 require actual allocation and stock stack eligibility. Semantics and verifier budgets remain unchanged; nonmonotonic complete-boundary timings do not isolate a per-spill price or whole-kernel speed.

## Decision and rule location

[Design Compilation and Performance](../../docs/design.md) own LLVM optimization and measured call costs. The [private-stack lesson](px2-private-stack-call-chains.md) owns the separate stock eligibility observation.

## Notice it early

Count every value live across the boundary and inspect generated spills/JIT stack mode. Compare same-source called and inline controls, retaining actual field effects.

## Related lessons

[px2 jit zero stack frames](px2-jit-zero-stack-frames.md), [assembly stack and vectors](assembly-stack-and-vectors.md), [performance attribution](performance-attribution.md).

The October 16 [scheduler arithmetic composition](../../experiments/proto/archive/performance/sched-composed-word-arithmetic/analysis.md)
shows the same allocation issue without a new call: early MOV32 selection
shrinks cputime's composed body 362→354 instructions but grows nine→ten spill
slots and 20→23 stack accesses. Selecting only adjacent physical-register pairs
after allocation gives 358 instructions while preserving nine slots/20 accesses.
Vruntime instead benefits more early (176 instructions/one slot versus 185/two
late). All compiled scalar forms match 65,536 separate-native records each;
no new timings were taken. Fewer instructions or narrower values alone cannot
select a universal placement or price a spill. Raw:
`results/proto-sched-composed-word-arithmetic-20261016-01/`.
