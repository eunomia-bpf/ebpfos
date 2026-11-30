# More recovery calls did not remove native timing history monotonically

Increasing warmup does not necessarily converge monotonically to history-independent timing. Choosing the first apparently stable recovery count can hide a later sign reversal in a short-call comparison.

## What happened

In [d6d856c2](https://github.com/eunomia-bpf/ebpfos/commit/d6d856c2), the [native history-recovery prototype](../../experiments/proto/archive/performance/native-history-recovery/analysis.md)
kept the measured loop's code and aligned scratch fixed. After 256 calls
through self or foreign targets, it inserted 0/1/2/4/8/16/64/256 calls to the
measured function before timing sixteen calls. All targets had identical
instructions and scratch accesses. One stock KVM guest matched 66,560 varied
input/storage checks and 6,464 history, recovery and timed sums each on
2026-10-10.

Zero recovery showed positive paired medians of 44 TSC ticks for 1/8/64
foreign targets. One recovery call gave zero medians, with ranges including
zero. At 2–64 recovery calls, medians reversed to -22 ticks; three consecutive
trial groups all had negative medians. At 256 calls, aggregate medians were
zero and all trial-group middle halves included zero. Identical-history
controls had zero medians throughout. These are elapsed TSC ticks, not CPU
cycles; every elapsed sample was a multiple of 22 ticks.

## Root cause

The positive penalty disappeared after one call in this setup, but that does
not establish history independence for every longer warmup or a universal
recovery count. More warmup can change a short comparison's sign. Preserve
recovery length, paired order and identical-history controls rather than
selecting a warmup count from one apparently converged measurement.

The observed nonmonotonic distributions are established by the retained samples; predictor, fetch, wrapper and temporal mechanisms remain unisolated. The source does not justify a causal explanation or a universal recovery threshold.

## Options and trade-offs

One fixed warmup length costs little work but can select a favorable phase of this experiment. Sweeping recovery counts with identical-history controls costs additional samples and exposes the sign changes. Hardware isolation would require further controls, not deleting inconvenient lengths. Product dispatch changes based on this native sweep would impose effort and performance risk without a measured BPF benefit. Linux behavior and stock verification were unchanged; the sweep serves [Design Measurement/P6](../../docs/design.md), with source values and storage checked alongside timing.

## Decision and rule location

This control combines branch histories, code-fetch state, wrapper control
flow and temporal effects. It does not isolate hardware causes or imply a
BPF optimization. The previous [history result](px2-native-call-history.md)
used a different wrapper protocol and executable addresses; comparing their
absolute tick differences would introduce those changes too. No compiler,
verifier or kernel rule changed. Raw:
`results/proto-native-history-recovery-20261010/`, compressed.

## Notice it early

Include zero, short and sustained recovery lengths, rotate paired order, report trial-group spreads, and preserve the identical-history controls. Keep elapsed TSC ticks distinct from hardware cycles and avoid comparing absolute times from different wrappers/executables as though only recovery changed.

## Related lessons

[Native call history](px2-native-call-history.md), [complete batch context](px2-direct-history-batch-context.md), [resident JIT timing spread](px2-resident-jit-timing-spread.md), [performance attribution](performance-attribution.md).
