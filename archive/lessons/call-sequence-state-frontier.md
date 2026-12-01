# Read calls advanced the call sequence without changing file state

Total call order and mutation progress are different quantities. Requiring them to be equal can reject a coherent object after a read-only gap.

## What happened

The 2026-08-18 [historical independent-dispatch-plan](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-plan.md) and [historical independent-dispatch-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-result.md) explicitly replace equality with `publish_frontier <= reader_frontier = writer_frontier <= call_sequence`. The committed `c6e13569` KVM oracle performed two append/read rounds with a read-only gap and found both role maps equal while the retained E4 map stayed unchanged. Raw `/home/will/workspace/ebpfos/results/split-dispatch-committed-20260818a`. This establishes that declared file workload only.

The [August 21 private-conversion result](https://github.com/eunomia-bpf/ebpfos/blob/31fc84fe13b4ad9178c66a565b5d38eadf1118ad/docs/tmp/provider-split-20260818/split-private-conversion-result.md) records the same distinction during the August 21 conversion preflight. At `results/split-private-convert-preflight-20260821a/`, the host reported the missing stock-BusyBox four-OFD marker, but the guest's first causal failure was the partial-reader conversion returning errno 91. The old precondition compared a role frontier with the global call sequence; the correction compared each role with its own state frontier. Thus the missing final marker was a consequence of the earlier failure, not a diagnosis of it. This is the report's historical diagnosis; this workstream has not executed the old control or inferred a new current-runtime failure from it. See also [missing markers versus causal failures](end-of-test-summary-versus-event-timeline.md).

## Root cause

Reads participate in ordering but do not append bytes. Equating event and state counters overconstrains the source protocol.

## Options and trade-offs

One counter is simpler but loses the distinction needed for coherence and recovery. Separate frontiers cost bookkeeping and must be bound to actual state, not merely equal numbers. Source-specific mutation semantics in compiled runtime preserve Linux behavior; the stock verifier separately checks memory safety. No performance advantage was measured for the counter distinction.

## Decision and rule location

[Design P4/P5 and replacement](../../docs/design.md) owns Linux state, typed exports and atomic replacement; [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps runtime policy in compiled components and stock verification unchanged. These hand-written native/BPF experiments are retired; their bounded results are not a compiled switching proof.

## Notice it early

Insert nonmutating calls between mutations. Check both abstract bytes and each counter’s defined event, including failed and partially committed operations.
