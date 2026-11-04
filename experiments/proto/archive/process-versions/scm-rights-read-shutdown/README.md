# Read shutdown leaves queued SCM_RIGHTS owners alive

**Question:** Does `shutdown(SHUT_RD)` release files queued on a Unix datagram
socket, or do they survive until receive or close?

**Setup:** Queue two distinct native pipe-like readers, close their source
descriptors and sender, then either shut down receiving or leave it unchanged.
Hold the queue for 30 ms. Dispose of it by receiving both files, receiving
without ancillary space, or closing the receiver. Test both ring/linear send
orders three times per shutdown/disposal combination in real four-vCPU KVM
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 36 cases passed. Read shutdown took 0.570–1.560 µs and left
both queued reader files alive throughout the hold. Receives after shutdown
still returned the queued data and original files; payloads matched. Receiving
without ancillary space or closing the socket released both readers. After
draining, shutdown sockets still reported `POLLIN`, while a nonblocking receive
returned `EAGAIN`. All 72 objects were freed and module unload succeeded.

**What it teaches:** Read shutdown changes socket state without disposing of
queued owners. A runtime must account for queue destruction separately from
shutdown and readiness. This native diagnostic executes no eBPF or replacement.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-read-shutdown).
Raw: [`results/px1-scm-rights-read-shutdown-20261010a/`](../../../../../results/px1-scm-rights-read-shutdown-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-read-shutdown --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-read-shutdown/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-read-shutdown/measurements.csv
```

Next question: if the receiving socket has a duplicated descriptor, does
closing one descriptor leave its queued files alive until the final descriptor
closes or receives the message?
