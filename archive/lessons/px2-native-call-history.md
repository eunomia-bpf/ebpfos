# Short native batches retained effects of prior target history

A fixed code address and scratch array do not make short-entry timing independent of previous calls. Long warm batches can hide costs seen immediately after other targets, while very short brackets can approach the observed sample granularity.

## What happened

[f0d4f057](https://github.com/eunomia-bpf/ebpfos/commit/f0d4f057), the [native call-history prototype](../../experiments/proto/archive/performance/native-call-history/analysis.md),
kept the measured loop's instructions, address and aligned scratch fixed.
Before timing it called either the same function or cyclic sets of 1/2/8/64
other functions through the same native indirect jump. All other functions
performed identical arithmetic and scratch accesses. One stock KVM guest
matched 66,560 varied input/storage checks, 3,030 history sums and 3,030 timed
sums on 2026-10-10.

For sixteen-call measured batches, foreign histories added median 44 TSC
ticks for 1/2/8 targets and 66 for 64; paired middle halves were positive.
Identical histories had zero median. One-call differences approached the
observed sample granularity: all elapsed samples were multiples of 22 ticks.
These are elapsed TSC ticks, not hardware CPU cycles or an identified clock
resolution.

For 4,096 calls, 1/2/8-target paired ranges crossed zero. The 64-target
median was 2,288 extra ticks, but its final trial group's range also crossed
zero, and the identical-history control had a broad spread. A long batch
alone does not characterize short entry behavior.

## Root cause

Prior target history changed the measured short-batch distributions while measured code and storage stayed fixed. The control does not isolate predictor, code-fetch or temporal mechanisms. Multiples of 22 TSC ticks are observed granularity, not an identified clock resolution or hardware-cycle conversion.

## Options and trade-offs

Long warmed batches reduce some overhead and describe sustained execution, but cannot stand in for short-entry behavior. Rotating prior target sequences, pairing order and including identical-history controls requires more diagnostic work and exposes the observed sensitivity. Controlling each hardware mechanism would need further experiments. Changing product dispatch or adding per-call instrumentation based on these native timings would add cost without an established cause. The native control changes no Linux source or stock admission and supports [Design P4/P6 Measurement](../../docs/design.md); it supplies no BPF speedup or universal call price.

## Decision and rule location

Keep prior target sequences and batch lengths alongside code and storage
placement when investigating performance. This control does not isolate
branch prediction from code-fetch or temporal effects, establish a universal
call price, or explain BPF JIT timing. It changes no compiler, kernel or
verifier rule. Raw: `results/proto-native-call-history-20261010/`, compressed.

## Notice it early

Compare short and sustained batches under the same code/storage setup. Label TSC ticks separately from hardware cycles, retain sampling granularity and trial-group spreads, and test identical-history pairs.

## Related lessons

[Resident JIT timing](px2-resident-jit-timing-spread.md), [native scratch costs](px2-native-scratch-access-boundaries.md), [early timing resolution](../../docs/dev/lessons/early-boot-timing-resolution.md), [performance attribution](performance-attribution.md).
