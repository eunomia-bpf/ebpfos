# Closing entries before draining existing calls

**Question.** The migration probes waited up to 509 ms for readers. Does
closing entries prevent new work from extending the drain, and what happens
if an already-active call sleeps?

**Setup.** Native C++ in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0. Four workers execute bounded
1,024-operation batches. A condition-variable gate closes new entries and
waits for the active batches to leave. Sixteen publications increment a
generation only after draining and hold entries closed for 1 ms. Check saved
generations and completed batches during every closed interval. Finally hold
one existing reader asleep for 100 ms and measure the drain again.

**Result.** 127,151 batches; zero mixed generations or completed batches
during closed intervals; 55 arrivals blocked by closure. Ordinary drain:
0.000770–10.02 ms, median 4.60 ms. Existing sleeping reader:
97.77 ms drain (sleep began before the request).

**What it teaches.** Closing entries excludes new readers from the set that
must drain; it does not make existing sleepers disappear. The observed
ordinary drain has scheduler noise and is not a wall-time bound. This gate
adds bookkeeping once per batch, so it does not establish zero-cost ordinary
calls or a kernel scheduler/runtime switching protocol. It is not a direct
performance comparison with the earlier shared-lock workloads.

**Raw.** `results/px1-entry-gate-20261010a/`: compressed console/build logs,
commands and summary.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/runtime/quiescent-entry-gate --native \
  --out results/px1-entry-gate-new
```
