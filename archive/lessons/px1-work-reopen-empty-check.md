# Retained requests were stranded by a stale reopening check

A switch can retain every request yet leave the replacement idle forever. A final queue check performed while producers still cannot schedule is stale if requests arrive before scheduling is reopened.

## What happened

On 2026-10-10 [9de2c9cb](https://github.com/eunomia-bpf/ebpfos/commit/9de2c9cb) forced 64 distinct requests between the empty check and enabling one disabled native work item. After flushing, all 64 remained retained and stranded with enabled idle work. Four enable-first cases and eight shared-producer-lock cases delivered all 768 positive requests exactly once through the new callback. See [the four-vCPU KVM report](../../experiments/proto/archive/runtime/work-reopen-race/analysis.md) and `results/px1-work-reopen-20261010a/console.log.gz`. Both code bodies stayed mapped and callbacks were blocked until producers finished; this was no arbitrary-interleaving proof or eBPF test. Shared-lock sections measured 0.17–1.71 μs including timer overhead; other policies timed different fragments, so their `reopen_ns` values are not comparable costs.

## Root cause

Producer enqueue attempts failed while the item was disabled. Enabling did not replay them; the runtime still used its saved empty decision. Request retention and the ordering that restores forward progress are separate obligations.

## Options and trade-offs

Check-then-enable is cheap but loses this progress obligation. Enable-before-check lets later producers schedule themselves; enabling and checking under the producer’s FIFO lock makes earlier requests visible and later requests schedulable at one ordering point. The latter adds a critical section and requires context/lock-order analysis. These choices preserve this distinct-request source’s state, fit P4/P5, and need a compiled, stock-admitted implementation before product credit. A native FIFO diagnostic does not establish general liveness, IRQ suitability, unloading safety or bounded latency.

## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state preservation and coordinated effect rebinding; the [request report](../../experiments/proto/archive/runtime/work-request-coalescing/analysis.md) distinguishes requests from scheduling invocations. This evidence adds no native product runtime or new admission rule.

## Notice it early

Place arrivals before, inside and after reopening. After producers finish and work is flushed, inspect retained requests together with pending/busy state; zero data loss alone is insufficient.

## Related lessons

[px1 work enqueue not request](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request), [px1 rollback pending work](px1-rollback-pending-work.md), [effect ledger retirement](effect-ledger-retirement.md).
