# Cyclic queued owners wait for collection to be scheduled

**Question:** Are reader files attached to a cycle of queued Unix sockets
reclaimed after the last external socket descriptor closes, and how long
does collection take?

**Setup:** Two Unix datagram receivers each queue the other receiver and
one native pipe-like reader. Close source readers and senders. Request
collection by creating and closing an unrelated socket pair while one
external receiver descriptor remains; observe a collector return and hold
for 30 ms. Close the last receiver, then request collection immediately or
after a 30 ms quiet observation. A native return probe counts/times `unix_gc`.
Test both ring/linear assignments and last-receiver choices four times per
policy in four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 32 KVM cases passed. Rooted collection preserved both readers.
All 16 quiet cases retained both for 30.012–30.576 ms after losing their
external root, with no collector return during that interval. An unrelated
socket release then requested collection; both reader releases were observed
1.282–5.034 ms after trigger start across all cases. All 64 objects were freed;
69 collector calls entered/returned with no missed probes, and unload succeeded.

**What it teaches:** Removing the last descriptor does not ensure prompt
collection of cyclic owners. Retirement needs collection scheduling and
actual file-release completion. This instrumented native diagnostic executes
no eBPF or component replacement and gives no uninstrumented timing guarantee.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[failed-build CSV](build-diagnostic.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-cycle-collection).
Raw: [`results/px1-scm-rights-cycle-collection-20261010b/`](../../../../../results/px1-scm-rights-cycle-collection-20261010b)
and the [failed host build](../../../../../results/px1-scm-rights-cycle-collection-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-cycle-collection --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-cycle-collection/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-cycle-collection/measurements.csv
```

Next question: does a reader retained outside an otherwise unreachable socket
cycle survive collection of that cycle, and does its own final close release
the original object cleanly?
