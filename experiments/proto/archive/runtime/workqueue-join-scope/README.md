# Which execution does a work-item join wait for?

**Question:** With both executions of a migrated work item held, does item
cancellation wait for the destination body alone, and does destination queue
flushing leave the source body alive?

**Setup:** One native callback and initialized work item execute on a normal
unbound source queue and a high-priority unbound destination queue. Independent
completion gates hold both bodies. After both enqueues finish, a separate
kthread calls item cancellation, destination queue flush, or source queue flush,
six cases each. Observe the join, release destination first, observe again,
then release source. Real four-vCPU KVM runs Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. All code, state and queues remain allocated.

**Result:** All 18 cases passed and all 36 entries retained their tags.
Cancellation and destination flush returned after destination release with
source activity still one; cancellation returned false despite having waited.
Source flush stayed blocked through another 30.339–30.966 ms observation after
destination completion, then returned 164.110–513.350 us after source release.
Final flushing of both queues left zero active or pending work.

**What it teaches:** Overlapping executions retain separate queue ownership.
An item's current pool association cannot summarize their combined lifetime.
The cancellation API comment says migration is supported without racing
enqueues, but this run shows a narrower join after simultaneous cross-pool
execution, with no enqueue racing the join. Migration deliberately breaks the
same-queue non-reentrance condition; the discrepancy needs that scope stated.
No eBPF admission, actual code reclamation or product runtime was tested.

[Analysis](analysis.md), [18-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/delayed-work-and-queue-retirement.md#px1-workqueue-join-scope).
Raw: [`results/px1-workqueue-join-scope-20261010a/`](../../../../../results/px1-workqueue-join-scope-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary builds were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/workqueue-join-scope --out results/NEW-RUN
python3 experiments/proto/archive/runtime/workqueue-join-scope/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/workqueue-join-scope/measurements.csv
```

Next question: when a process changes its creation view while another process
sleeps on an inherited pipe-like object, do object-bound operations preserve
wakeup and EOF after the last writer closes?
