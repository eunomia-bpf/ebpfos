# Sleeping inherited pipe objects keep their creation view

**Question:** When a creator changes view while another process sleeps on its
inherited pipe-like object, are data wakeup and last-writer EOF preserved?

**Setup:** A native module creates two anonymous endpoint files sharing a
64-byte queue. View A has a ring layout/algorithm; B has a linear layout/algorithm.
Task names select creation only; each object's file operations stay bound.
A child in the opposite view inherits the reader and sleeps. The parent changes
creation view, checks a new object's byte roundtrip, then wakes the old reader
with 32 bytes. After it sleeps again, close one of two writer aliases, observe
it, then close the last alias. Six cases per original view in real four-vCPU
KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 12 cases passed. Old objects retained their original view;
new objects used the changed view. All 24 payload transfers matched. Closing
one alias kept a writer reference and produced no EOF during 30.118–34.190 ms
observations. Last-writer close woke EOF reads in 67.390–252.310 us. All 24
objects were freed, with no wrong-layout accesses or remaining objects;
module removal succeeded.

**What it teaches:** A creation-view change must not redirect a sleeping
operation or replace its object's wait queue. Writer lifetime belongs to the
open file description: fork/dup aliases delay its final release and EOF.
Task names are a diagnostic selector, not an implemented kernel-view runtime.
This bounded native device does not implement full POSIX pipes, compiled eBPF,
layout migration or actual live code replacement.

[Analysis](analysis.md), [12-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-sleeping-pipe-views.md).
Raw: [`results/px1-sleeping-pipe-views-20261010a/`](../../../../../results/px1-sleeping-pipe-views-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/sleeping-pipe-views --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/sleeping-pipe-views/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/sleeping-pipe-views/measurements.csv
```

Next question: does a signal interrupting this inherited reader preserve its
object binding under `SA_RESTART`, and does an unrestarted `EINTR` remove the
wait-queue entry without changing later data/EOF behavior?
