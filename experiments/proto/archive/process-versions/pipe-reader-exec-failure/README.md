# Failed exec preserves the sibling's blocked read and descriptor

**Question:** If exec fails before committing to a new image, do a sibling's
blocked read and its close-on-exec descriptor remain intact?

**Setup:** Native ring and linear pipe-like objects, each with an empty reader
blocked in a child thread. Child main calls literal `execve` on either a missing
path (`ENOENT`) or a small executable file with an unsupported format
(`ENOEXEC`). Reader has `FD_CLOEXEC` set or cleared. Parent drops its reader
alias, observes the wait after failure, waits another 30 ms, then supplies
32 tagged bytes. Three cases per layout/error/flag combination in real
four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

**Result:** All 24 cases passed. Every failure returned the expected errno;
the descriptor flag, object identity and original blocked read remained intact.
All reads completed through their first entry with 32 matching bytes, on the
same reader TID, with zero interrupted waits. All final reader releases saw
clean wait state; all 24 objects were freed and module unload succeeded.
Failed exec calls took 6.410–27.300 us for `ENOENT` and 35.870–97.370 us for
`ENOEXEC`; these are bounded guest measurements, not switching costs.

**What it teaches:** An exec attempt is not a lifetime boundary. These failures
occur before sibling termination and close-on-exec processing, leaving the old
call and file usable. A runtime must distinguish failed preparation from a
committed transition. This native diagnostic executes no eBPF or replacement.

[Analysis](analysis.md), [24-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-pipe-reader-exec-failure.md).
Raw: [`results/px1-pipe-reader-exec-failure-20261010a/`](../../../../../results/px1-pipe-reader-exec-failure-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-reader-exec-failure --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/pipe-reader-exec-failure/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/pipe-reader-exec-failure/measurements.csv
```

Next question: does a reader sent with `SCM_RIGHTS` but still queued in a Unix
socket retain its file and operations after every installed reader descriptor
has been closed, and what finally releases that queued owner?
