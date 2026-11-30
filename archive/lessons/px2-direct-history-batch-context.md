# Native history effects depended on the complete batch call structure

A measured callee's unchanged instructions do not make two timing protocols equivalent. Replacing the timed call form also changes surrounding control flow and addresses, so a difference between executables cannot identify the cost of that one call or its hardware cause.

## What happened

In [f40cf396](https://github.com/eunomia-bpf/ebpfos/commit/f40cf396), the [direct-history prototype](../../experiments/proto/archive/performance/native-direct-history/analysis.md)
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

## Root cause

The earlier negative recovery medians disappeared even in the new indirect batch. Its batch instructions, executable addresses and execution window had also changed. The recorded controls establish sensitivity to the complete protocol, while the factor removing the reversal remains unresolved. All direct middle halves include zero; effects smaller than the observed 22-tick granularity remain unmeasured.

## Options and trade-offs

Holding the callee and scratch fixed removes some confounds cheaply, but does not fix caller control flow, prior targets or bracket work. Matching entire batch bodies and pairing self/foreign histories within each call mode costs assembly inspection and more runs, and narrows the inference. Subtracting direct and indirect totals would mix their contexts rather than price one jump. A generic compiler optimization needs actual compiled Linux/BPF evidence under [Design P4/P6 Measurement](../../docs/design.md); this native control changed no source semantics or stock checks and supplies no such gain.

## Decision and rule location

[Design Measurement](../../docs/design.md) owns native comparisons and measured performance claims. The [retained full report](../history/2026-10-10-proto-native-direct-history-rounds.md) describes complete batches and within-mode paired comparisons. No product dispatch or verifier rule changed.

## Notice it early

Compare caller and wrapper disassembly, addresses, recovery sequence and bracket operations as well as the measured callee. State whether pairs compare histories within a call mode or compare call modes themselves, and retain zero-crossing spreads.

## Related lessons

[Recovery nonmonotonicity](px2-history-recovery-nonmonotonic.md), [native call history](px2-native-call-history.md), [branch encoding](px2-exported-loop-branch-encoding.md), [fixed-code scratch costs](px2-native-scratch-access-boundaries.md).
