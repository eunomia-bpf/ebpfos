# Canceling delayed work does not close future enqueues

**Question:** Does synchronous delayed-work cancellation prevent a later
producer from enqueueing again, and how does disabling differ?

**Setup:** A native module uses one tagged old callback on a private ordered
queue. Compare cancellation, one disable and two disables, each with either a
pending 500 ms timer or an entered body sleeping on a completion. A separate
producer captures the queue/item references before removal, then attempts a
50 ms enqueue after the API returns. Six cases per combination run in
four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 36 cases passed. Both operations canceled or drained the initial
instance. Cancellation accepted all 12 later enqueues, executing old code again;
disabling rejected all 24. In all 12 nested cases the second disable returned
false but still added a hold. Subsequent cancellation preserved both holds:
one enable still rejected scheduling, while the second enabled it. All 24
explicit resume enqueues ran once. All 54 callback entries retained their tags.

Pending-instance removal took 0.45–1.81 us. Sleeping-body drain took
10.333–12.053 ms, including a deliberate 10 ms release hold and scheduling.
These observations include clocks and establish no latency bounds.

**What it teaches:** Cancellation removes one instance and joins its body;
disabling also closes the item's enqueue path until every disable hold is
released. Its return value describes prior pending state, not whether it added
a hold. The runtime must preserve nested owners' holds. Disabling does not
release a producer's captured object references: this producer is joined before
queue destruction. The experiment does not migrate layouts, replace code,
reclaim an old version or execute compiled eBPF.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/delayed-work-and-queue-retirement.md#px1-delayed-work-disable-depth).
Raw: [`results/px1-delayed-work-disable-20261010a/`](../../../../../results/px1-delayed-work-disable-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary module/initramfs files were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/delayed-work-disable --out results/NEW-RUN
python3 experiments/proto/archive/runtime/delayed-work-disable/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/delayed-work-disable/measurements.csv
```

Next question: `mod_delayed_work` adjusts an existing delay. After canceling or
disabling the item, does this producer obey the same exclusion, and what does
its return value mean for a new arm versus an update?
