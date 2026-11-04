# A receiver descriptor alias keeps queued files alive

**Question:** Does closing one of two descriptors for a receiving socket
release its queued files, or can the remaining descriptor retain them?

**Setup:** Duplicate a Unix datagram receiver with `F_DUPFD_CLOEXEC`. Queue
two distinct native pipe-like readers, close their source descriptors and
sender, then close either the original receiver descriptor or its duplicate.
Hold the remaining descriptor for 30 ms. Receive both files, consume without
ancillary space, or close the last receiver descriptor. Test both ring/linear
send orders three times per close/disposal combination in real four-vCPU KVM
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 36 cases passed. Closing the first receiver descriptor took
0.390–0.680 µs and left both queued readers alive through the hold. The
remaining descriptor recovered both original layouts and checked payloads,
or released both readers by consuming without ancillary space or closing.
All 72 objects were freed and module unload succeeded.

**What it teaches:** Descriptor removal and socket destruction have different
lifetimes. A surviving socket alias retains the receive queue and its file
owners. This native diagnostic executes no eBPF or component replacement.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-socket-alias).
Raw: [`results/px1-scm-rights-socket-alias-20261010a/`](../../../../../results/px1-scm-rights-socket-alias-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-socket-alias --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-socket-alias/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-socket-alias/measurements.csv
```

Next question: if the receiving socket is itself queued in another
`SCM_RIGHTS` message, does it retain its inner reader files after every
descriptor for that socket closes?
