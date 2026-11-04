# Failed mapping callbacks leave queued work behind

**Question:** If a failing mremap callback queues work before returning EIO,
does temporary VMA cleanup cancel it, or can that work run after the
destination VMA has closed?

**Setup:** Map three native reader pages, close the reader descriptor and
attempt an equal-size fixed move. The original driver callback queues a work
item that changes the original page payloads, then returns EIO. An ordered
workqueue has a blocker ahead of the item, so it remains pending through VMA
cleanup and a 30 ms hold. Allow the item to run or explicitly cancel it,
either with the restored source still mapped or after its last unmap and
reader release. A writer retains allocation for inspection. Two layouts,
two page states, two move modes, two release points and two dispositions
give 32 native KVM cases.

**Result:** All 32 passed. Failed moves took 4.910–42.070 µs. Every work item
remained pending after temporary-destination cleanup. All 16 allowed items
ran through original methods and changed their pages; eight ran after all
VMAs and the reader were gone. Explicit cancellation returned true in all
16 controls, took 0.950–7.150 µs and prevented both invocation and write.
All 3,072 snapshot bytes matched their expected changed or retained values.
All 32 objects and 96 pages were freed.

**What it teaches:** An error and a closed temporary VMA do not undo a work
registration performed by the failing callback. That effect needs its own
inverse and allocation/code lifetime. Queued cancellation worked here;
executing-work cancellation is a different question. No eBPF replacement
or code retirement was performed.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/delayed-work-and-queue-retirement.md#px1-mapping-failed-work).
Raw: [`results/px1-mapping-failed-work-20261010a/`](../../../../../results/px1-mapping-failed-work-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-failed-work --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-failed-work/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-failed-work/measurements.csv
```

Next question: when the effect has already started before rollback, does
cancel_work_sync prevent its write or merely wait for it, and how much does
that wait delay removal?
