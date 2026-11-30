# Re-adding a wake entry did not wake its already sleeping task

A sleeping task does not reevaluate readiness just because its wait entry is re-added. Replacement can preserve state and callback identity while still losing the event that should resume the task.

## What happened

On 2026-10-10 [b28d53b1](https://github.com/eunomia-bpf/ebpfos/commit/b28d53b1) detached the entry of a confirmed sleeping native task, published persistent readiness, woke the empty queue, and re-added the entry with new code. The task remained asleep for the 20.23 ms observation window; an explicit repair wake released it. Eight detach/recheck and eight linked-entry rebinding cases woke once through the new callback, with no old callbacks and an empty queue after `finish_wait`. See [the four-vCPU KVM report](../../experiments/proto/archive/runtime/wait-entry-rebind/analysis.md), `results/px1-wait-rebind-20261010b/console.log.gz`. Both native bodies stayed mapped; no sleeping frame was restarted and no eBPF admission was tested. Positive join latencies include scheduling and establish no bound.

## Root cause

Wake traversal had no entry to visit during detachment. The already descheduled task could not inspect the retained condition until someone woke it; re-linking alone supplied no notification.

## Options and trade-offs

Detach/re-add is simple but loses this wakeup. Rechecking after re-addition and waking again recovers this persistent level condition, with extra work; it cannot reconstruct an expired transient event. Changing the callback while keeping membership under the queue lock avoids the gap and synchronizes with wake traversal, but needs ownership and in-flight callback reasoning. Exclusive waiter order, arbitrary removal, layout changes and code retirement remain untested. These obligations fit P4/P5; the choice needs compiled stock-admitted code and broader protocol reasoning, not a trusted native bridge.

## Decision and rule location

[Design Safety](../../docs/design.md) owns effect rebinding and faithful wait behavior. [The wait handover idiom](../history/idioms/wait-handover.md) supplies the current design discussion; the diagnostic introduces no admission rule or product runtime.

## Notice it early

Confirm the task is actually asleep before replacement. Publish readiness and wake while membership is absent, then inspect both condition and task state. Test persistent conditions separately from transient events and exclusive waiter order.

## Related lessons

[px1 work reopen empty check](px1-work-reopen-empty-check.md), [detached wait membership](detached-wait-membership.md), [px1 entry restart partial effects](px1-entry-restart-partial-effects.md).
