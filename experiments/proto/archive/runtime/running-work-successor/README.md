# Modifying sleeping work creates a serialized successor

**Question:** When an old work body has entered and sleeps, does modifying
its delay create a successor, and can that successor overlap or replace it?

**Setup:** A native module holds the first body on a completion in an unbound
workqueue allowing four active items. Modify its delayed item with zero or
50 ms delay, optionally modify again to zero or 50 ms, six repetitions of
each combination. Wait for any successor timer to expire while the first
body remains held. An unrelated work item must finish on another worker
before release. Real four-vCPU KVM runs Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 36 cases passed. Running-only work had no pending bit; the first
modification returned false and created one pending successor. All 24 second
modifications returned true and changed that successor, with no extra body.
After any timer expiry, every case had running-plus-pending work and only the
first entered body. The unrelated item ran on a distinct worker. After release,
the successor ran on the original worker in all cases, with observed peak
activity one and retained tags across 72 callback entries.

Final 50 ms delays kept the first body held for 50.858–53.793 ms. Release
through successor completion and queue flush took 62.37–6,530.97 us,
including a retained 6.53 ms outlier. These include clocks and scheduling;
there is no latency-bound or performance-comparison claim.

**What it teaches:** Running and pending are separate states. Modification
can queue a future old callback without replacing or restarting the current
call. Repeated modifications coalesce into one successor. Linux's non-overlap
guarantee requires the callback, item and destination queue to remain unchanged;
this test keeps all three stable. Retirement must join both current and queued
execution. No function replacement, old-code reclamation, BTF migration or
compiled eBPF execution is claimed.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-running-work-pending-successor.md).
Raw: [`results/px1-running-work-successor-20261010a/`](../../../../../results/px1-running-work-successor-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary builds were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/running-work-successor --out results/NEW-RUN
python3 experiments/proto/archive/runtime/running-work-successor/extract.py \
  results/NEW-RUN experiments/proto/archive/runtime/running-work-successor/measurements.csv
```

Next question: can rebinding the stored work callback while its old body runs
invalidate this serialization, and how does a stable outer entry with an
entry-time version snapshot behave instead?
