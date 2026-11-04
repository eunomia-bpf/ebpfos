# Delayed work survives ordinary flushing

**Question:** Does a workqueue flush account for delayed work still held by its
timer, and what must finish before the queue can be destroyed?

**Setup:** A native module queues one tagged old callback with a 500 ms delay
on a private ordered workqueue. Compare `flush_workqueue`,
`flush_work(&dwork.work)`, `cancel_delayed_work_sync` and
`flush_delayed_work`, six cases each in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. Both the timer and work pending flag
are observed before the operation. The queue and state stay allocated during
observation; final delayed-work cancellation precedes queue destruction.

**Result:** Both 24-case runs passed. In the final run, both ordinary flushes
left all 12 delayed timers pending; callbacks ran 500.620–502.933 ms after
enqueue with the retained tags. Cancellation prevented all six callbacks.
Delayed-work flush ran all six immediately, 52.46–88.39 us after enqueue,
500 ticks before original expiry. Cancellation took 0.36–0.65 us;
delayed-work flush took 71.04–123.13 us including execution and scheduling.
Clocks are included; these are no latency bounds. The guest selected kvm-clock
but marked TSC unstable, so these timings are not a performance comparison.

**What it teaches:** A delayed item is a timer producer plus a future work
callback. Its work pending flag does not mean it is already on the queue.
Ordinary queue/item flushing misses that timer stage. Use the delayed-work
operation before destroying the destination queue: cancellation drops the
pending effect, while delayed flush executes it early. That semantic difference
matters for retained progress and migration. There is no compiled eBPF,
actual old-code unloading, BTF migration or global reference proof claim.

[Analysis of both runs](analysis.md), [final CSV](measurements.csv),
[initial CSV](measurements-a.csv),
[lesson](../../../../../archive/lessons/delayed-work-and-queue-retirement.md#px1-delayed-work-timer-stage).
Raw: [`results/px1-delayed-work-retirement-20261010a/`](../../../../../results/px1-delayed-work-retirement-20261010a)
and [`results/px1-delayed-work-retirement-20261010b/`](../../../../../results/px1-delayed-work-retirement-20261010b),
retained compressed and untracked. Run b removes a too-strict assertion about
whether delayed flush waited; it repeats the measurement with the published
source. The existing image was read in place; temporary builds were removed.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/delayed-work-retirement --out results/NEW-RUN
python3 experiments/proto/archive/runtime/delayed-work-retirement/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/delayed-work-retirement/measurements.csv
```

Next question: does synchronous delayed-work cancellation prevent a later
producer from enqueueing again, and how does disabling delayed work differ?
