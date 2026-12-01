# Per-CPU object lifetime does not imply current-CPU identity

A valid per-CPU pointer can keep naming the old CPU after its holder migrates.

## What happened

On 2026-10-10 the prototype workstream recorded:

A native KVM control retained a per-CPU pointer, released its preemption-
disabled region, then migrated to another CPU. Over 64 transitions on four
CPUs, the pointer remained valid but continued to name the original CPU;
writing it changed the original slot, leaving the executing CPU's slot alone.
Bounds and object lifetime did not preserve “this CPU” semantics.

This is native evidence, not BPF admission or a new product representation.
Context and per-CPU rules remain in `docs/design.md` P7 and
`docs/idioms/per-cpu-pointers.md` (owned by workstream U).
Evidence: `archive/experiments/proto/archive/native-abi/percpu-migration/README.md`, compressed raw
output in `results/px3-percpu-migration-20261010-02/`.

This lessons workstream did not rerun its reported KVM experiment.

## Root cause

Object bounds and lifetime preserved the allocation, not the source current-CPU selection.

## Options and trade-offs

Keeping a pointer across migration is cheap but changes this-CPU semantics. Reacquiring it at a source-valid context point preserves selection at extra compiler/context effort. Pinning CPU through the actual operation is another option where Linux already requires it; invented pinning can change scheduling. P4/P7 needs the real context contract, and native evidence does not grant a stock BPF capability or performance result.

## Decision and rule location

[Design Safety and P4/P7](../../docs/design.md) owns the context, whole-call and independent-progress requirements; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest bounded evidence. This native diagnostic adds no product path or verifier rule.

## Notice it early

Force migration between selection and use; check both old and executing CPU slots.

## Related lessons

[percpu delta](percpu-delta.md), [execution context](../../docs/dev/lessons/execution-context.md).
