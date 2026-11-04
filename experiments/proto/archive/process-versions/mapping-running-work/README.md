# Cancellation waits for an executing callback without undoing its write

**Question:** When an effect queued by a failed mremap has already started,
does cancel_work_sync prevent its write or merely wait for it, and how much
does that wait delay removal?

**Setup:** The original native mremap method queues a page-changing work item,
then returns EIO. Compare an item held pending behind a queue blocker with
one paused inside its body before writing. A client thread calls cancellation;
the main thread waits for ioctl entry, holds for 10 or 40 ms and releases an
executing body. Test with source still mapped or after its last VMA/reader
release. A writer retains allocation for inspection. Two layouts, two page
states, two release points, two holds and two work states give 32 KVM cases.

**Result:** All 32 passed. Pending cancellation returned true in
1.850–20.790 µs and prevented invocation/write. Executing cancellation
remained blocked, then returned false after the body wrote and finished:
10.331–10.442 ms with 10 ms holds, 40.344–40.543 ms with 40 ms holds.
Eight bodies wrote after all VMAs and the reader were gone. All 3,072
snapshot bytes matched expected changed or retained values. All 32 objects
and 96 pages were freed.

**What it teaches:** Synchronous cancellation joins running code; it does not
interrupt that body or roll back its write. Its Boolean reports removal of
pending work, not whether it waited. Retirement needs that join, while
rollback must separately account for the body's completed effects. This
native diagnostic performs no eBPF replacement or actual code retirement.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-running-work.md).
Raw: [`results/px1-mapping-running-work-20261010a/`](../../../../../results/px1-mapping-running-work-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-running-work --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-running-work/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-running-work/measurements.csv
```

Next question: does munmap wait for an in-flight original file fault before
closing its VMA, and how long can a sleeping fault extend that wait?
