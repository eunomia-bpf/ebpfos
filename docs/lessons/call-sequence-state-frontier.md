# Read calls advanced the call sequence without changing file state

Total call order and mutation progress are different quantities. Requiring them to be equal can reject a coherent object after a read-only gap.

## What happened

The 2026-08-18 [historical independent-dispatch-plan](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-plan.md) and [historical independent-dispatch-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-result.md) explicitly replace equality with `publish_frontier <= reader_frontier = writer_frontier <= call_sequence`. The committed `c6e13569` KVM oracle performed two append/read rounds with a read-only gap and found both role maps equal while the retained E4 map stayed unchanged. Raw `/home/will/workspace/ebpfos/results/split-dispatch-committed-20260818a`. This establishes that declared file workload only.

## Root cause

Reads participate in ordering but do not append bytes. Equating event and state counters overconstrains the source protocol.

## Options and trade-offs

One counter is simpler but loses the distinction needed for coherence and recovery. Separate frontiers cost bookkeeping and must be bound to actual state, not merely equal numbers. Source-specific mutation semantics in compiled runtime preserve Linux behavior; the stock verifier separately checks memory safety. No performance advantage was measured for the counter distinction.

## Decision and rule location

[Design P4/P5 and replacement](../design.md) owns Linux state, typed exports and atomic replacement; [AGENTS.md](../../AGENTS.md) keeps runtime policy in compiled components and stock verification unchanged. These hand-written native/BPF experiments are retired; their bounded results are not a compiled switching proof.

## Notice it early

Insert nonmutating calls between mutations. Check both abstract bytes and each counter’s defined event, including failed and partially committed operations.
