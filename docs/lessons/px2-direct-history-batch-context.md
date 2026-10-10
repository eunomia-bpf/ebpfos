# Native history effects depended on the complete batch call structure

The [direct-history prototype](../../experiments/proto/native-direct-history/README.md)
used two native assembly batch loops in one stock KVM guest. Their 107-byte
bodies matched except relative address operands: one called the measured
loop directly, the other called a shared native indirect jump. Both reached
the same measured function and scratch. Foreign-history calls always used
the indirect jump; recovery used each mode's own batch. KVM matched 66,560
varied input/storage checks and 8,080 history, recovery and timed sums each
on 2026-10-10.

With zero recovery, indirect histories over 1/64 foreign targets added median
22 TSC ticks to a sixteen-call measured batch, with positive middle halves
(22–44). Direct medians were 0–22, with every middle half including zero.
One recovery call gave zero indirect medians; two or more gave zero medians
in both modes and all trial groups. All elapsed samples were multiples of
22 ticks. Direct-path effects below that observed granularity remain open.
These are elapsed TSC ticks, not CPU cycles or an identified clock resolution.

The [preceding recovery prototype](px2-history-recovery-nonmonotonic.md)
had negative medians after two and sixteen recovery calls. Those did not
recur even with the new indirect batch. Its batch instructions and addresses,
along with the execution window, changed: the result does not identify
which change removed the reversal or isolate a hardware cause.

Retain the entire batch call structure, recovery sequence and paired controls
with code-quality measurements. Equality of the measured callee alone does
not fix its execution context. This is no BPF admission result, jump price
or compiler optimization. No product, verifier or kernel rule changed. Raw:
`results/proto-native-direct-history-20261010/`, compressed.
