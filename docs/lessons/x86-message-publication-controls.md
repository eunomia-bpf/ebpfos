# A clean x86 message-passing control did not distinguish ordering variants

The [message-publication prototype](../../experiments/proto/message-publication/README.md)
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

The trade-off is between a quick architecture-specific control and a test
that distinguishes the desired memory-model obligation. Inspection of the
native instructions explains what this control can answer; a source-level
ordering argument or a suitable architecture/model is still needed for
general acquire/release fidelity. [Design P4](../design.md) and
[AGENTS.md](../../AGENTS.md) retain the existing semantics and honest-evidence
requirements; no new gate follows from zero observations.

Evidence: compressed `results/px3-message-publication-20261010-03/`, including
native disassembly and separate four-vCPU KVM runs. Timings include scheduler
and coordinator work and cannot isolate barrier cost.
Related: [worker overlap and weak controls](litmus-negative-controls-and-start.md),
[backend selection](llvm18-acquire-release-selection.md).
