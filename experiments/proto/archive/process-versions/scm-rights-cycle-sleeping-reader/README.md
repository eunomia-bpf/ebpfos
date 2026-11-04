# An entered read survives socket-cycle collection

**Question:** If a sleeping read is the only reader-file owner outside an
unreachable Unix socket cycle, does collection leave that call and its
original reader alive until wakeup?

**Setup:** Two Unix datagram receivers each queue the other receiver and a
native pipe-like reader. Start one read using the opposite task creation
selector, verify its registered wait and sleeping task state, then close
every reader descriptor and sender. Request collection with one receiver
descriptor retained, hold for 30 ms, close it and request collection again.
After the peer reader releases, hold the entered read for another 30 ms,
then finish it with tagged data or a non-restarting signal. Test both
ring/linear assignments, selected readers, last receivers and finish methods
twice: 32 cases in four-vCPU KVM Linux. A native return probe observes
`unix_gc`.

**Result:** All 32 cases passed. Collection released the peer reader within
1.443–3.431 ms of request start. The entered read retained its reader and
registered wait for another 30.116–30.221 ms with no reader descriptor open.
All 16 data wakes returned 32 correct bytes (512 total); all 16 signals
returned `EINTR` without replay. Both paths removed the wait and released the
reader cleanly. All 64 objects were freed, 74 collector calls entered/returned
with no missed probes, and unload succeeded.

**What it teaches:** Removing queued references does not cancel or join an
entered sleeping call. Its file reference and original wait remain live until
that attempt unwinds. Retirement must account for these separately. This
instrumented native diagnostic executes no eBPF or component replacement;
its counters do not establish native frame quiescence.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-cycle-sleeping-reader).
Raw: [`results/px1-scm-rights-cycle-sleeping-reader-20261010a/`](../../../../../results/px1-scm-rights-cycle-sleeping-reader-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/measurements.csv
```

Next question: two sleeping reads share the same queued reader; after
collection, does finishing one leave that reader pinned until the other
returns?
