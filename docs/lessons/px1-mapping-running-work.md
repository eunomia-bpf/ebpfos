# Synchronous cancellation joined a later write without undoing it

The [native KVM prototype](../../experiments/proto/mapping-running-work/README.md)
queues a page-changing work item from an original mremap method that returns
EIO. All 32 cases distinguish an item held pending from one already entered
and sleeping before its write. Pending cancellation returns true and prevents
both invocation and write. Executing cancellation stays blocked, then returns
false after the released body writes and finishes. Eight writes occur after
all VMAs and the reader are gone, with a companion writer retaining allocation
and independently pinning original native code.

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

The [analysis](../../experiments/proto/mapping-running-work/analysis.md) and
[32-row CSV](../../experiments/proto/mapping-running-work/measurements.csv)
cite retained compressed raw at `results/px1-mapping-running-work-20261010a/`.
Pending cancellation takes 1.850–20.790 µs. Executing calls take
10.331–10.442 ms with an intentional 10 ms hold or 40.344–40.543 ms with
40 ms holds. These are controlled waits and instrumented elapsed times,
not latency bounds. All 3,072 snapshot bytes match expected changed/retained
values; all 32 objects and 96 pages are freed. Two exact serial splits are
joined only for parsing; raw retains the watchdog and unload messages, plus
unattributed long move and thread-entry observations. No eBPF replacement,
transaction undo or actual old-code reclamation was performed. LS owns the index.
