# A queued receiver socket retains its own queued reader files

**Question:** Can a receiver socket owned only by another `SCM_RIGHTS`
message retain its inner reader files after every descriptor for it closes?

**Setup:** Queue two distinct native pipe-like readers on an inner Unix
datagram receiver. Queue that receiver socket in an outer Unix datagram,
then close all source reader and inner receiver descriptors and both senders.
Hold for 30 ms. Recover both message levels and read payloads, discard the
outer message without ancillary space, close the outer receiver, or recover
and close the inner receiver without reading it. Four cases per send order
and action in real four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 32 cases passed. Both readers survived through the nested
queued owner and hold. Recovery preserved both original layouts and 512
checked payload bytes. Discarding the outer message or closing the recovered
inner socket released both readers. All final releases were already visible
at the first inspection; all 64 objects were freed and module unload succeeded.
Recovering the inner message took 2.230–3.580 µs.

**What it teaches:** Queued ownership can extend through another socket's
receive queue. Tracking direct descriptors or one queue level misses live
reader owners. This native diagnostic executes no eBPF or replacement.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-nested-receiver).
Raw: [`results/px1-scm-rights-nested-receiver-20261010a/`](../../../../../results/px1-scm-rights-nested-receiver-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-nested-receiver --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-nested-receiver/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-nested-receiver/measurements.csv
```

Next question: if queued receiver sockets form a cycle with reader files
attached, are the readers reclaimed after the last external descriptor
closes, and how long does collection take?
