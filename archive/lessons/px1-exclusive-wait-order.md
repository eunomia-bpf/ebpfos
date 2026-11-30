# Re-adding an exclusive wait entry changed the next resource recipient

Removing and re-adding a wait registration can change which already sleeping task receives the next resource, even when replacement holds the queue lock and loses no notification.

## What happened

On 2026-10-10 [cbe8d647](https://github.com/eunomia-bpf/ebpfos/commit/cbe8d647) enrolled three descheduled tasks in order 0,1,2 in four-vCPU native KVM. Removing/appending task 0’s exclusive entry changed order to 1,2,0; task 1 consumed the single resource in all eight cases. Unchanged and linked-callback replacement selected task 0 in eight cases each. All 72 tasks eventually consumed one resource and every queue emptied. See [the report](../../experiments/proto/archive/runtime/exclusive-wait-order/analysis.md), `results/px1-exclusive-wait-order-20261010a/console.log.gz`. Both native bodies stayed mapped; no in-flight callback or sleeping frame moved, and there was no eBPF admission.

## Root cause

Exclusive insertion appends at the tail; wake traversal visits list order and stops after its budget of successful exclusive wakes. Re-creation retained flags and locking but changed order.

## Options and trade-offs

Linked callback replacement preserves local position at small update cost but still needs ownership/in-flight reasoning. Rebuilding entries can support new storage layouts with more migration effort, yet must preserve the source’s ordering state where observable. Blind tail reinsertion changes this behavior. P4/P5 require faithful registration state and eventually compiled stock-admitted switching. Timings include clock/scheduling overhead and establish neither global FIFO behavior nor starvation/latency bounds.

## Decision and rule location

[Design Safety](../../docs/design.md) owns faithful waits, effect rebinding and abstract state. The native diagnostic supplies a controlled counterexample, not a product protocol.

## Notice it early

Test the identity of the first resource recipient, not just eventual delivery counts. Hold notification timing fixed while checking queue position before/after replacement.

## Related lessons

[px1 wait rebind wakeup gap](px1-wait-rebind-wakeup-gap.md), [px1 exclusive wait flags](px1-exclusive-wait-flags.md), [effect ledger retirement](effect-ledger-retirement.md).
