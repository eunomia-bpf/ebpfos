# Short native batches retained effects of prior target history

The [native call-history prototype](../../experiments/proto/native-call-history/README.md)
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

Keep prior target sequences and batch lengths alongside code and storage
placement when investigating performance. This control does not isolate
branch prediction from code-fetch or temporal effects, establish a universal
call price, or explain BPF JIT timing. It changes no compiler, kernel or
verifier rule. Raw: `results/proto-native-call-history-20261010/`, compressed.
