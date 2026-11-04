# A retained reader survives socket-cycle collection

**Question:** Does a reader held outside an otherwise unreachable Unix socket
cycle survive collection, keep its original methods, and release cleanly on
its own final close?

**Setup:** Two Unix datagram receivers each queue the other receiver and a
native pipe-like reader. Duplicate one reader, then close both source readers
and senders. Request collection while one receiver descriptor remains and
hold for 30 ms. Close that receiver and request collection again. Check the
unretained reader's release, read tagged data through the retained reader with
the opposite task creation selector, hold it for another 30 ms, then close it.
Test both ring/linear assignments, retained-reader choices and last-receiver
choices four times in four-vCPU KVM Linux. A native return probe observes
`unix_gc`.

**Result:** All 32 cases passed. The unretained reader released within
1.214–2.328 ms of collection request start. The retained reader kept its
original methods, returned all 1,024 checked bytes, remained present for
30.114–30.256 ms, and released cleanly on its final close (2.410–15.740 µs).
Every case observed a collector return counter while the peer reader was
still present. All 64 objects were freed; 67 collector calls entered/returned
with no missed probes, and unload succeeded.

**What it teaches:** A reference to a non-socket file protects that file but
does not root the socket cycle holding another reference to it. Removing
queued owners and completing final file releases are separate events. This
native diagnostic executes no eBPF or component replacement; its counters
and timings do not establish native frame quiescence or performance bounds.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-cycle-retained-reader).
Raw: [`results/px1-scm-rights-cycle-retained-reader-20261010a/`](../../../../../results/px1-scm-rights-cycle-retained-reader-20261010a),
retained compressed and untracked. The existing image was read in place;
temporary builds were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/measurements.csv
```

Next question: if a sleeping read is the only owner outside the socket cycle,
does collection leave that call and its original reader alive until wakeup?
