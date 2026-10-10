# Per-CPU object lifetime does not imply current-CPU identity

A native KVM control retained a per-CPU pointer, released its preemption-
disabled region, then migrated to another CPU. Over 64 transitions on four
CPUs, the pointer remained valid but continued to name the original CPU;
writing it changed the original slot, leaving the executing CPU's slot alone.
Bounds and object lifetime did not preserve “this CPU” semantics.

This is native evidence, not BPF admission or a new product representation.
Context and per-CPU rules remain in `docs/design.md` P7 and
`docs/idioms/per-cpu-pointers.md` (owned by lane U).
Evidence: `experiments/proto/percpu-migration/README.md`, compressed raw
output in `results/px3-percpu-migration-20261010-02/`.
