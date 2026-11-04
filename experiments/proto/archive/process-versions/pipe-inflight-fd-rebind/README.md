# An entered read keeps its file after the fd is replaced

**Question:** If another thread replaces a reader fd while its read stays
blocked without a signal, does that read finish on the old object while the
next read selects the replacement?

**Setup:** A native ring and linear pipe-like object have different layouts,
operations and wait queues. Reader/controller threads share one fd table.
While the first read sleeps, controller either leaves its fd alone or calls
`dup2` from the other reader. Prefill the new object, observe the first read,
then wake it with old-object bytes. Hold the reader before its next call to
inspect file release and entry counts. Check its next data read and EOF.
Six cases per original layout/policy in real four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; no signals are sent.

**Result:** All 24 cases passed. All first reads returned old-object bytes,
even after replacement made the fd point to the other layout. The old reader
file remained alive while the read slept, then was released after return in
all 12 replacements. Subsequent reads selected the replacement; controls
stayed on the original object. Both objects recorded zero interrupted waits.
`dup2` took 0.750–1.610 us. All 48 objects were freed and module unload succeeded.

**What it teaches:** Rebinding a descriptor affects the next lookup, while an
entered kernel operation retains its selected file, code and wait queue. A
post-return ioctl through the same fd describes its current binding, not the
file used by the completed call. This is a bounded native device with diagnostic
creation selectors, not actual code replacement, migration or compiled eBPF.

[Analysis](analysis.md), [24-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-pipe-inflight-fd-rebind.md).
Raw: [`results/px1-pipe-inflight-fd-rebind-20261010a/`](../../../../../results/px1-pipe-inflight-fd-rebind-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-inflight-fd-rebind --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/pipe-inflight-fd-rebind/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/pipe-inflight-fd-rebind/measurements.csv
```

Next question: when a process exits with a blocked reader, does exit remove its
waiter and release the old file before the object can retire?
