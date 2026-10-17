# A synchronous item join can leave an older queue's execution alive

When one work item has outstanding executions on different worker pools, a synchronous operation can join its currently associated execution while leaving an older execution alive. Retirement must account for the executions actually dispatched, rather than read an item's latest queue association as a global lifetime guarantee.

## What happened

On 2026-10-10 [ce472051](https://github.com/eunomia-bpf/ebpfos/commit/ce472051) published
the [native KVM prototype](../../experiments/proto/archive/runtime/workqueue-join-scope/README.md), which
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

The [analysis](../../experiments/proto/archive/runtime/workqueue-join-scope/analysis.md) and [18-row CSV](../../experiments/proto/archive/runtime/workqueue-join-scope/measurements.csv) record four-vCPU/512-MB KVM, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 and QEMU 8.2.2. Raw: `results/px1-workqueue-join-scope-20261010a/`. All callback code, queues and state remained allocated until final joins; there was no eBPF admission, product runtime or actual reclamation.

## Root cause

Item cancellation's flush lookup searches the pool represented by the item's
current association. Each executing worker retains accounting for its own
queue. Moving one item therefore does not move every old execution's lifetime
into its new queue. A component retirement ledger must retain outstanding
executions and their original queues, rather than infer global quiescence from
an item's latest association or the word “sync.”

## Options and trade-offs

Draining before a queue move avoids this simultaneous-execution setup but delays publication and cannot erase source moves that intentionally permit overlap. Recording each outstanding execution's original queue/version preserves that overlap and requires more runtime accounting. Flushing the destination alone is simpler and demonstrably insufficient; flushing both known queues after release supplied full joins. Broader queue flushes may wait for unrelated work and need bounded retirement/progress analysis. The imposed 30 ms holds dominate these timings, so no switch-speed or call-overhead claim follows. [Design P4/P5/P6/Safety](../design.md) requires source scheduling fidelity and completed old calls; unchanged stock acceptance of a compiled runtime remains untested.

## Decision and rule location

[Design Safety](../design.md) owns execution lifetime and effect-ledger rebinding. The prototype's [API discussion](../../experiments/proto/archive/runtime/workqueue-join-scope/analysis.md) retains both inspected source behavior and the following contract ambiguity:

The cancellation API comment says migration is supported and no execution
remains on return without racing enqueues. That broad wording does not describe
this observed simultaneous cross-pool case. The experiment intentionally breaks
the separate same-workqueue non-reentrance condition. Preserve the measured
counterexample and that scope; this prototype does not resolve upstream contract
intent or establish a bug within the non-reentrance guarantee. No compiled eBPF,
actual code reclamation or product runtime was tested.

## Notice it early

Use independent old/new release gates and complete both enqueues before starting the join. Release the destination first, confirm a full destination flush, and test whether the source gate still holds a body. A false cancellation result reports prior pending state, not absence of waiting; body-end markers precede callback tails. The source-flush control in the cited analysis supplies the distinguishing join.

## Related lessons

[Queue identity](px1-workqueue-identity.md), [callback identity](px1-work-callback-identity.md), [flush generations](px1-work-flush-generations.md), [flush return versus completion](flush-return-versus-work-completion.md).
