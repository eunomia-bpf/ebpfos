# Failed callback cleanup did not reverse its workqueue effect

A driver callback can publish another effect before failing. Removing its temporary VMA and last reader file does not cancel separately queued work or complete the original callback's pending page writes. [Native counterexample and explicit inverse](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

## What happened

On 2026-10-10 [995a50b8](https://github.com/eunomia-bpf/ebpfos/commit/995a50b8576f10107c1e8f47831c48b6ee7a5bbc) publishes 32 four-vCPU/512-MiB KVM cases, dirty native Linux 7.1.8 #63, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. The native module/static C++17 client perform no BPF admission or replacement. [Identity and cases](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-failed-work/README.md)
queues a page-changing work item from an original mremap method, then returns
EIO. An ordered queue's separate blocker holds that item pending. All 32
cases restore the source and close the temporary destination, yet retain
pending work. Sixteen allowed items later run through original methods;
eight run after all source VMAs and the reader file are gone. The original
pages change even though the move failed. A companion writer retains the
allocation and independently pins native code, making this controlled
observation safe rather than executing retired code.

## Root cause

The trap is treating temporary-object cleanup or an error return as the
inverse of every registration made inside the failing callback. This work
item has a separate lifetime and retains an original function target. An
effect ledger must record it before failure can unwind and supply its own
inverse, with allocation/code retention until cancellation or execution
finishes. A VMA close that only releases mapping ownership supplies no
workqueue cancellation automatically.

All 16 explicit cancel_work_sync controls remove the pending item and prevent
both invocation and page writes. They return true in 0.950–7.150 µs. This is
pending-item cancellation: it says nothing about preventing the side effects
of a callback already executing. Both control groups then release the
blocker and flush the queue before allocation cleanup.

Local [`kernel/mm/mremap.c`](../../kernel/mm/mremap.c) restores translations
and removes the temporary VMA on callback error, without knowing arbitrary
work registered by that callback. [`kernel/mm/vma.c`](../../kernel/mm/vma.c)
invokes the driver's close before dropping its file; this fixture's close
does not cancel work. [`kernel/kernel/workqueue.c`](../../kernel/kernel/workqueue.c)
provides the separate cancellation and flush operations. No product rule
or actual driver cleanup was changed; this is a deliberately incomplete
callback inverse compared with explicit pending cancellation.

## Options and trade-offs

Relying on VMA close is inexpensive and leaves the work pending. Explicit `cancel_work_sync` removes all sixteen still-pending items here; subsequent flush joins the queue, at fixture scheduling/drain cost. Letting work run while retaining its captured allocation/code preserves that source effect but cannot serve as rollback of page changes. Canceling already-running work needs a different side-effect/inverse argument and is untested. A generic compiled ledger must preserve source effects and record their actual inverses without native fallback, per-call accounting or budget changes. No compiled runtime acceptance or production cancellation cost was measured. [Design P3–P6/Safety](../design.md), [allowed/canceled control and exclusions](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

The [analysis](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md) and
[32-row CSV](../../experiments/proto/archive/process-versions/mapping-failed-work/measurements.csv)
cite retained compressed raw at `results/px1-mapping-failed-work-20261010a/`.
All 32 objects and 96 pages are freed; opens/closes balance at 64, and all
3,072 snapshot bytes match changed or retained values. Queue-to-entry delays
of 30.247–32.525 ms are dominated by the intentional 30 ms hold and are not
ordinary queue latency. One exact mouse-message split is joined only for
parsing; raw remains unchanged. Instrumented timings establish no bound,
and no eBPF replacement or code retirement was tested. LS owns the index.

## Decision and rule location

[Design Safety effect ledger](../design.md) owns registration/inverse and captured-version obligations; [AGENTS.md](../../AGENTS.md) owns bounded execution evidence. This deliberately incomplete native callback inverse is a control, not a product fix or an accusation about every driver. The writer/control descriptors retain allocation/code, and final flushing adds a join beyond counters. Eighteen repeated unload-summary fields record one run. [Primary analysis](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

## Notice it early

Observe enqueue, failure, temporary cleanup, last-reader release, actual work entry and completion separately. Test a pending cancellation while a deterministic blocker holds the item, then compare allowed original page writes; keep executing/rearming producers outside this control's claim. [Recorded ordering and snapshots](../../experiments/proto/archive/process-versions/mapping-failed-work/analysis.md).

## Related lessons

[Displaced-destination rollback](px1-mapping-move-rollback.md), [shutdown leaves work](px1-timer-shutdown-leaves-work.md), [workqueue join scope](px1-workqueue-join-scope.md), [effect rollback](switching-rollback-state.md).
