# A synchronous item join can leave an older queue's execution alive

[This native KVM prototype](../../experiments/proto/workqueue-join-scope/README.md)
held both executions of one unchanged work item and callback on separate
normal/high-priority unbound queues. Both enqueues finished before any join;
no enqueue raced with synchronization. Independent gates released destination
first and source later.

All six `cancel_work_sync` cases stayed without return during an initial
30 ms observation, then returned 137.790–175.170 us after destination release
while the source body remained held. Its false return described prior pending
status, despite waiting. Six destination-flush cases behaved similarly. A
further full destination flush still left source activity one in all 12 cases.
Six source-flush controls stayed blocked through another 30 ms observation
following destination completion, then returned only after source release.
All 36 entries retained their tags; final flushing of both queues left no
active or pending work.

Item cancellation's flush lookup searches the pool represented by the item's
current association. Each executing worker retains accounting for its own
queue. Moving one item therefore does not move every old execution's lifetime
into its new queue. A component retirement ledger must retain outstanding
executions and their original queues, rather than infer global quiescence from
an item's latest association or the word “sync.”

The cancellation API comment says migration is supported and no execution
remains on return without racing enqueues. That broad wording does not describe
this observed simultaneous cross-pool case. The experiment intentionally breaks
the separate same-workqueue non-reentrance condition. Preserve the measured
counterexample and that scope; this prototype does not resolve upstream contract
intent or establish a bug within the non-reentrance guarantee. No compiled eBPF,
actual code reclamation or product runtime was tested.

[Analysis, API discussion and retained raw path](../../experiments/proto/workqueue-join-scope/analysis.md)
and [18-row CSV](../../experiments/proto/workqueue-join-scope/measurements.csv)
provide the evidence. Lane LS maintains the lesson index.
