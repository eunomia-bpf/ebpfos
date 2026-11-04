# A descriptor-limited peek preserves every queued file

**Question:** If `MSG_PEEK` runs out of descriptor slots partway through two
files, does the queued message retain both for a later receive?

**Setup:** Queue two distinct native pipe-like reader files in one Unix
datagram, then close their source descriptors and sender. Fill the receiver's
descriptor table under soft `RLIMIT_NOFILE=32`; free zero, one or two slots.
Peek with ancillary space for both files. Restore capacity, close peek copies,
hold the queue for 30 ms, then consume it and read checked payloads through
both returned files. Test both ring/linear send orders six times in real
four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 36 cases passed. The peek installed exactly the available
prefix and reported `MSG_CTRUNC` when fewer than two slots were free, while
both queued readers remained alive. Closing peek copies left both alive
through the hold. Every later receive returned both files in original order
with their original layouts; 2,304 payload bytes matched. All 72 objects were
freed and module unload succeeded. One-slot peeks took 2.390–9,401.280 µs;
the large observation is retained.

**What it teaches:** Peek truncation applies to the temporary installation
attempt, leaving the original queued owners intact. Closing its installed
prefix does not retire the queued files. This is a native ownership diagnostic;
it executes no eBPF or component replacement.

[Analysis](analysis.md), [36-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/scm-rights-lifetimes.md#px1-scm-rights-partial-peek).
Raw: [`results/px1-scm-rights-partial-peek-20261010a/`](../../../../../results/px1-scm-rights-partial-peek-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/scm-rights-partial-peek --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/scm-rights-partial-peek/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/scm-rights-partial-peek/measurements.csv
```

Next question: does `shutdown(SHUT_RD)` release files queued on a Unix
datagram socket, or do they survive until receiving the message or closing
the socket?
