# More recovery calls did not remove native timing history monotonically

The [native history-recovery prototype](../../experiments/proto/native-history-recovery/README.md)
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

The positive penalty disappeared after one call in this setup, but that does
not establish history independence for every longer warmup or a universal
recovery count. More warmup can change a short comparison's sign. Preserve
recovery length, paired order and identical-history controls rather than
selecting a warmup count from one apparently converged measurement.

This control combines branch histories, code-fetch state, wrapper control
flow and temporal effects. It does not isolate hardware causes or imply a
BPF optimization. The previous [history result](px2-native-call-history.md)
used a different wrapper protocol and executable addresses; comparing their
absolute tick differences would introduce those changes too. No compiler,
verifier or kernel rule changed. Raw:
`results/proto-native-history-recovery-20261010/`, compressed.
