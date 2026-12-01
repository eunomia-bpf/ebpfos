# A clean x86 message-passing control did not distinguish ordering variants

A clean weak-ordering control cannot distinguish source ordering variants when the tested architecture emits the same instructions for both. A deliberately reversed publisher tests protocol sensitivity, not the necessity of a particular barrier.

## What happened

The [message-publication prototype](../../experiments/proto/archive/native-abi/message-publication/analysis.md), retained by [3f9943f9](https://github.com/eunomia-bpf/ebpfos/commit/3f9943f9),
observed zero stale payloads in 10,000 trials each of native acquire/release,
compiled locked ordering, and their compiler-order-only controls, on
2026-10-10. Readers did see ready in all four cases. Native disassembly
merged acquire/release and compiler-order-only publication into the same
loads/stores. Thus a clean weaker control is expected for this x86 operation
sequence and cannot show whether the stronger compiled barriers matter.
This is a different limitation from the earlier store-buffering test's
insufficient worker overlap.

A publisher deliberately setting ready before data, with a 10-microsecond
gap in the native carrier, produced 7,164 native and 807 compiled stale
reads. Stronger reader ordering did not repair the wrong publication order.
This establishes that the harness can detect that protocol error. It says
nothing about an ordering instruction being necessary for the original
sequence on x86, or about allowed outcomes on another architecture.

## Root cause

The native disassembly makes the two source variants identical for this x86 sequence. Inference: absence of stale observations under that control cannot identify the added ordering mechanism. The reversed writer changes the protocol as well as the observed outcomes.

## Options and trade-offs

The trade-off is between a quick architecture-specific control and a test
that distinguishes the desired memory-model obligation. Inspection of the
native instructions explains what this control can answer; a source-level
ordering argument or a suitable architecture/model is still needed for
general acquire/release fidelity. [Design P4](../../docs/design.md) and
[CONTRIBUTING.md](../../CONTRIBUTING.md) retain the existing semantics and honest-evidence
requirements; no new gate follows from zero observations.

A deliberately wrong publication order is cheap and demonstrates detection of that error, but cannot prove all allowed executions or source memory-model fidelity. A source ordering argument and discriminating architectural/model controls need more effort; stronger scratch atomics can add write traffic and contention. Stock admission of the chosen operations establishes neither protocol correctness nor a runtime speedup. Coordinated batch timings include wakeups and scheduling.

## Decision and rule location

[Design P4](../../docs/design.md) retains the source memory-model obligation. The prototype is a bounded negative control, with zero image-function admission credit, and leaves general ordering fidelity open.

## Notice it early

Compare actual native instructions before interpreting a clean weaker control. Record ready observations as well as stale reads and distinguish protocol violations from outcomes that isolate memory ordering.

## Related lessons

Evidence: compressed `results/px3-message-publication-20261010-03/`, including
native disassembly and separate four-vCPU KVM runs. Timings include scheduler
and maintainer work and cannot isolate barrier cost.
[Worker overlap and weak controls](litmus-negative-controls-and-start.md),
[backend selection](llvm18-acquire-release-selection.md).
