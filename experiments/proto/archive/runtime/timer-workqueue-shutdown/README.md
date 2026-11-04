# Timer shutdown leaves old work to drain

**Question:** In a timer/workqueue cycle, does shutting down the timer also
release queued or sleeping work's old code and data?

**Setup:** A native diagnostic module runs in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. An expired timer queues one work item
on a private ordered queue. Either a sleeping blocker keeps that item queued,
or the old work body itself sleeps on a completion. Compare
`timer_delete_sync` with `timer_shutdown_sync`, six cases per combination.
After inspecting the work, release it after an imposed 10 ms hold and flush
the queue. The work reads retained fields and tries to restart its timer.

**Result:** All 24 cases passed. Both timer operations left six queued and
six sleeping work items in their respective controls. All 24 old work bodies
eventually ran once with their original tags. Deletion allowed all 12 later
timer callbacks; shutdown suppressed all 12. Work draining took
10.827–15.378 ms, including the hold and scheduling. Timer operations took
0.080–0.200 us with the initial callback already at its end; these are neither
retirement bounds nor throughput measurements.

**What it teaches:** Closing the timer's enqueue path does not retire work
already carrying an old callback or executing old code. Drain that work before
retiring code/state. Draining work after ordinary timer deletion can leave a
new timer pending. Final cleanup always shuts down the timer before destroying
the queue; code and state stay live through cleanup. This is native API evidence,
with no compiled eBPF execution, admission, actual version unloading or BTF
migration claim.

[Analysis](analysis.md), [24-row key data](measurements.csv),
[lesson](../../../../../archive/lessons/delayed-work-and-queue-retirement.md#px1-timer-shutdown-leaves-work).
Raw: [`results/px1-timer-workqueue-shutdown-20261010a/`](../../../../../results/px1-timer-workqueue-shutdown-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary module and initramfs files were removed. No whole-image batch ran.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/timer-workqueue-shutdown --out results/NEW-RUN
python3 experiments/proto/archive/runtime/timer-workqueue-shutdown/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/timer-workqueue-shutdown/measurements.csv
```

Next question: a delayed work item is still on its timer, rather than queued
for execution. Does flushing the workqueue account for it, and what must be
canceled before queue destruction?
