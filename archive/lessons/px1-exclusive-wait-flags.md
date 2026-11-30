# Default wait-entry flags changed how many tasks a wake released

Position, callback and task identity do not fully specify a wait registration. Rebuilding it with default flags can change wake traversal while preserving its place in the queue.

## What happened

On 2026-10-10 [187c9bf2](https://github.com/eunomia-bpf/ebpfos/commit/187c9bf2) replaced the first of three sleeping native KVM tasks’ entries at the same position. Default flags woke tasks 0 and 1 in all eight cases despite `wake_up` returning 1. Unchanged and flags-preserving replacements woke only task 0 in eight cases each. All 72 tasks eventually resumed once and queues emptied. See [the report](../../experiments/proto/archive/runtime/exclusive-wait-flags/analysis.md), `results/px1-exclusive-wait-flags-20261010a/console.log.gz`. Readiness stayed true; no contested resource, code unloading, frame migration or eBPF admission was tested.

## Root cause

`init_waitqueue_func_entry` clears flags. A successful callback spends the wake budget only with WQ_FLAG_EXCLUSIVE; the rebuilt task’s first wake was uncharged, so traversal also woke the next exclusive task. The return value counts exclusive wakes rather than all released tasks.

## Options and trade-offs

Preserving the understood exclusive flag under the queue lock restored selection here with small migration effort. Copying arbitrary transient flags without lifecycle analysis could be wrong; keeping the old entry avoids reconstruction but still needs code/lifetime ownership. This is an observed scheduling change, not demonstrated resource corruption or a universal one-task wake guarantee. P4/P5 require complete source registration semantics; stock verification is unchanged and native timing supplies no compiled-call price.

## Decision and rule location

[Design Safety](../../docs/design.md) owns effect rebinding and faithful waiting. The diagnostic adds no runtime/admission rule.

## Notice it early

Count successful callback returns and task completions alongside wake’s return value. Compare flags independently of queue position and notification timing.

## Related lessons

[px1 exclusive wait order](px1-exclusive-wait-order.md), [px1 wait entry initialization](px1-wait-entry-initialization.md), [px1 wait rebind wakeup gap](px1-wait-rebind-wakeup-gap.md).
