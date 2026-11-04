# Synchronous cancellation joined a later write without undoing it

Synchronous cancellation is not callback interruption or state rollback, and a false return does not mean it performed no synchronization. Its Boolean describes pending-item removal while its join can wait for running code that still writes. [Measured distinction](../../experiments/proto/archive/process-versions/mapping-running-work/analysis.md).

## What happened

On 2026-10-10, [4413906e](https://github.com/eunomia-bpf/ebpfos/commit/4413906e) published the control and its extract. The existing four-vCPU, 512 MiB guest was native Linux 7.1.8 #63, built with GCC 13.3.0/GNU ld 2.42; the module and static C++17 client ran without eBPF or stock loads. [Exact setup](../../experiments/proto/archive/process-versions/mapping-running-work/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-running-work/README.md)
queues a page-changing work item from an original mremap method that returns
EIO. All 32 cases distinguish an item held pending from one already entered
and sleeping before its write. Pending cancellation returns true and prevents
both invocation and write. Executing cancellation stays blocked, then returns
false after the released body writes and finishes. Eight writes occur after
all VMAs and the reader are gone, with a companion writer retaining allocation
and independently pinning original native code.

## Root cause

The trap is interpreting cancel_work_sync as interruption or undo, or its
false return as absence of synchronization. That Boolean reports whether
pending work was removed; a running-only item is not pending. Joining its
body protects execution completion but preserves the body's later write.
Retirement needs that join. Rollback must account separately for completed
effects before claiming that original state remains unchanged.

Local [`kernel/kernel/workqueue.c`](../../kernel/kernel/workqueue.c)
implements pending removal/temporary disable, execution flush and ordinary
re-enable in __cancel_work_sync. It returns the pending-removal result. With
no racing enqueues, return means no pending/executing work remains, rather
than a callback restart or state restoration. This experiment keeps one
body and no successor; it tests no producer race or written-state undo.

The [analysis](../../experiments/proto/archive/process-versions/mapping-running-work/analysis.md) and
[32-row CSV](../../experiments/proto/archive/process-versions/mapping-running-work/measurements.csv)
cite retained compressed raw at `results/px1-mapping-running-work-20261010a/`.
Pending cancellation takes 1.850–20.790 µs. Executing calls take
10.331–10.442 ms with an intentional 10 ms hold or 40.344–40.543 ms with
40 ms holds. These are controlled waits and instrumented elapsed times,
not latency bounds. All 3,072 snapshot bytes match expected changed/retained
values; all 32 objects and 96 pages are freed. Two exact serial splits are
joined only for parsing; raw retains the watchdog and unload messages, plus
unattributed long move and thread-entry observations. No eBPF replacement,
transaction undo or actual old-code reclamation was performed. LS owns the index.

## Options and trade-offs

Removing a pending item prevents this invocation cheaply, but cannot stop an already executing body. Waiting synchronously preserves the source's callback completion and allocation lifetime, at a delay that grows with its outstanding sleep; it preserves rather than reverses later writes. A compiler/runtime that forcibly restarts the body or discards its effect would change Linux semantics. A proposed rollback protocol can record a compensating effect or delay publication until the body completes, but must establish the inverse and concurrency conditions separately. This native fixture tests neither alternative nor a compiled effect ledger. Stock admission would not itself prove that undo. [Source and scope](../../experiments/proto/archive/process-versions/mapping-running-work/analysis.md), [design Safety](../../docs/design.md).

## Decision and rule location

Keep invocation joins and state restoration as distinct obligations in [design Safety](../../docs/design.md). The fixture uses `cancel_work_sync` and queue flush with no racing producer, and keeps native code/allocation owned until cleanup; no product switch or verifier extension was selected. [Actual cleanup](../../experiments/proto/archive/process-versions/mapping-running-work/analysis.md).

## Notice it early

Establish pending versus entered state by handoff, record cancellation entry and return, and inspect payloads after the join. Test both pending prevention and a running body paused before its write, including after last reader release. A running-only item's cleared pending bit and false cancellation result must not be used as absence of a wait. Racing enqueue and written-state undo remain proposed separate controls. [32-case matrix](../../experiments/proto/archive/process-versions/mapping-running-work/measurements.csv).

## Related lessons

[Failed operation leaves queued work](delayed-work-and-queue-retirement.md#px1-mapping-failed-work), [running work with a pending successor](px1-running-work-pending-successor.md), [sleeping fault delays teardown](px1-mapping-sleeping-fault.md), [join scope](delayed-work-and-queue-retirement.md#px1-workqueue-join-scope).
