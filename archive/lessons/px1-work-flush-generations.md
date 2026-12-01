# A workqueue flush did not finish a self-rearming chain

Successful queue flushing does not establish that a self-rearming callback has no future invocations. A callback may queue its next generation after the flush has selected the generation to wait for, retaining old code and state after flush completion.

## What happened

On 2026-10-10 [dcdb1818](https://github.com/eunomia-bpf/ebpfos/commit/dcdb1818) held an old callback before tail enqueue in native KVM. The queue flush completed while the next invocation was still running. In eight other cases, `disable_work_sync` prevented the tail enqueue, drained the active callback and rejected an external enqueue. Explicit state migration and enable/queue under new code preserved id, flags and count across 64 new invocations per case. See [the report](../../experiments/proto/archive/runtime/rearming-work-migration/analysis.md) and `results/px1-rearming-work-20261010a/console.log.gz`.

The measured 11–24 ms drain includes a deliberate 10 ms hold and is no cancellation latency bound. Both implementations stayed mapped. This workstream did not repeat the experiment.

## Root cause

`__flush_workqueue` advances the queue work color before waiting for the preceding generation; a later requeue belongs to another generation.

## Options and trade-offs

Flush preserves ordinary queue semantics but is insufficient to close a self-producer. `disable_work_sync` keeps the disable count raised and drains this invocation, allowing stable conversion at the cost of temporarily stopping new work. Explicit enabling/requeue restores progress and must preserve the source’s intended multiplicity. `cancel_work_sync` also temporarily disables while draining, then allows enqueues again; this experiment does not show cancellation failing. A single-item disable does not close other entries or discover all holders. P5 needs compiled, stock-admitted discovery and retirement, not this manual native registry.

## Decision and rule location

[Design Safety](../../docs/design.md) owns effect retirement, epochs and coordinated migration. The native diagnostic separates flush from cancel/disable and adds no native product runtime.

## Notice it early

Hold the callback immediately before self-requeue; inspect pending/running generations after flush and after disabling, and identify all external producers.

## Related lessons

[px1 effect removal order](px1-effect-removal-order.md), [px1 queued callback state](px1-queued-callback-state.md), [effect ledger retirement](effect-ledger-retirement.md).
