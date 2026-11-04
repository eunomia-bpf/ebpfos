# One queued reader can retain two sleeping calls

**Question:** Two sleeping reads share the same queued reader. After socket
cycle collection, does finishing one leave that reader alive until the
other returns?

**Setup:** Two Unix datagram receivers each queue the other receiver and a
native pipe-like reader. Two threads read the same selected reader file
under the opposite task creation selector. Verify both entered and slept,
then close every reader descriptor and sender. Request collection with one
external receiver retained, hold for 30 ms, close it and collect again.
After the inactive peer reader releases, hold both calls for 30 ms. Finish
one with a 32-byte write or a targeted non-restarting signal, hold the
remaining call for 30 ms, then write a second tagged payload. Test both
ring/linear assignments, selected readers and last receivers, with two cases
per first finish method: 32 cases in four-vCPU KVM Linux.

**Result:** All 32 cases passed. Collection released the peer reader within
1.420–7.075 ms of request start. Finishing one read left the selected reader
with one active call and one waiter for another 30.114–30.325 ms. Only the
second return allowed final reader release. All 48 payload reads matched
1,536 bytes; 16 interrupted attempts returned `EINTR` without replay. All
64 objects were freed, 79 collector calls entered/returned with no missed
probes, and unload succeeded.

**What it teaches:** One open file description can have several entered
calls. Collection and first-call completion do not join the remaining call
or remove its wait. These native diagnostic counters measure the chosen
setup; they establish neither a product accounting scheme nor frame
quiescence. No eBPF or component replacement executes.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-cycle-two-readers).
Raw: [`results/px1-scm-rights-cycle-two-readers-20261010a/`](../../../../../results/px1-scm-rights-cycle-two-readers-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-cycle-two-readers --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/measurements.csv
```

Next question: does a memory mapping keep an original file and its methods
alive after every descriptor and queued reference is removed, until unmap?
