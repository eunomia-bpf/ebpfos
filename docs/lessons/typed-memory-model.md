# Repeated narrow contracts signaled a memory-model gap

If each new source record needs another narrow write or pointer contract, the compiler may be adapting to a model that cannot express the intended in-place typed kernel memory.

## What happened

The 2026-10-09 [kernel-write design](../idioms/kernel-writes.md) and [U archive](../history/2026-10-10-u-imports-rounds.md) record optional writers, constructors, pointer markers, record links and targeted stock controls. The archive freezes new narrow contracts while testing the operator-approved typed-object memory model; the `init_rt_rq` pilot had a native run but zero eBPF cases after a wrong BTF name. [Implementation U](../implementation.md) assigns BTF-typed pointers, pointer-chain reads and L1 field authority as the deciding control. The original lessons explicitly calls this a model question.

## Root cause

Inference: local pattern coverage was growing around the same provenance and write-authority mismatch. The contracts’ scoped successes do not establish a general shared-memory model.

## Options and trade-offs

More narrow rules are practical for closed fixtures but increase effort and exclusions without necessarily preserving general Linux sharing. Broadly trusted memory is convenient and unsound without type, extent, lifetime and exact source writes. A coherent typed-object model with a small stock KVM control clarifies feasibility before compiler rollout; it fits P3/P4 and avoids copies, but acceptance and performance remain open.

## Decision and rule location

[Implementation lane rules and U memory-model task](../implementation.md) require the half-page rule and stock control; [design function/type authority](../design.md) remains the required property.

## Notice it early

When another contract repeats the same bounds/provenance shape, compare the actual stock pointer kind against the intended kernel object model. Do not count a prepared fixture as execution.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [percpu delta](percpu-delta.md), [function type safety units](function-type-safety-units.md).
