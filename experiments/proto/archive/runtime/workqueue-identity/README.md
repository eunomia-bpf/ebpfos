# Workqueue identity affects overlap and cancellation

**Question:** With one unchanged callback and work item, can moving a successor
to another workqueue overlap the old body, and can item cancellation miss it?

**Setup:** A native module holds the first callback on a completion. Compare
same-queue requeueing, requeueing from a normal unbound queue to a high-priority
unbound queue, and draining before that move, six cases each. Each queue allows
four active items; an unrelated item confirms progress while the old body is
held. Both queues and all code/data remain allocated. Real four-vCPU KVM runs
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63. The migration control deliberately
breaks Linux's same-workqueue condition for non-reentrance.

**Result:** All 18 cases passed; all 36 body entries retained their tags.
Cross-queue successors overlapped the held old body in all six cases, on a
worker of nice -20 rather than the old worker's nice 0. Subsequent
`cancel_work_sync` returned false in 0.43–0.85 us while the old body was still
active, and advisory busy reporting was zero. Same-queue successors serialized.
Draining before migration prevented overlap and took 10.304–12.884 ms,
including an imposed 10 ms release hold. Final cleanup flushed both queues.

**What it teaches:** An unchanged callback address alone does not preserve
Linux work-item serialization. Queue/pool relationships also determine which
execution an item synchronization operation can find. Two queues can share a
worker pool; this experiment forces different pools with different priorities
and does not claim every queue change overlaps. No eBPF admission, code
reclamation or product runtime change was tested.

[Analysis](analysis.md), [18-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/delayed-work-and-queue-retirement.md#px1-workqueue-identity).
Raw: [`results/px1-workqueue-identity-20261010a/`](../../../../../results/px1-workqueue-identity-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary builds were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/workqueue-identity --out results/NEW-RUN
python3 experiments/proto/archive/runtime/workqueue-identity/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/workqueue-identity/measurements.csv
```

Next question: with both queue-migrated bodies held, does synchronous item
cancellation wait for only the destination body, and does flushing only the
destination queue leave the source body active?
