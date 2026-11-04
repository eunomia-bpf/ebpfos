# A fresh write while an older pipe writer sleeps

**Question.** Can a fresh small write merge into the last buffer while an
older writer still waits for a free pipe slot?

**Setup.** Native Linux in KVM, four vCPUs/512 MiB. Fill a two-slot pipe,
park three real `kernel_write` calls in order, then grow to four slots.
After A/B complete and C remains asleep, make one nonblocking user write D
through a separate open file description of the same pipe. Old requests are
1/7/4,096 bytes; fresh requests 1/7 bytes; hold for 3/20 ms, then read one
original page and join C. Two repetitions give 24 cases per guest.

**Result.** Each of two guests passes all 24 cases. All 16 fresh writes over
short old buffers append D to B without consuming a slot, while C retains
its original exclusive wait entry/function. Eight full-page controls return
`EAGAIN`. The histories are exactly `#`×8,192, A, B, D, C for merges, and
`#`×8,192, A, B, C for rejected attempts. Per guest, 72 original calls return
once, 24 fresh attempts append 64 bytes, and 295,168 bytes match through
24 EOFs. In the corrected guest, fresh writes take 1,790–6,740 ns for merges
and 1,390–5,760 ns for rejection; all samples and watchdog notices remain.

**What it teaches.** Slot exhaustion and last-page append space are different
conditions. A fresh call reaches the pre-loop merge path that the sleeping
call has already passed. Preserving only zero prior byte progress cannot
establish equivalent entry replay. The experiment measures fresh calls,
not an actual restarted or replaced component. It extends the
[existing resize/wait lesson](../../../../../archive/lessons/px1-sleeping-pipe-ring-resize.md).

**Raw paths.** `results/px1-pipe-fresh-writer-merge-20261010a/` and `...b/`.
The first guest passed but its extractor rejected duplicate `fresh_bytes`
labels. The second client changes only the request label. [Analysis](analysis.md)
and [61-record CSV](measurements.csv) retain both guests, exact serial
interruptions and the host failures. Compressed raw remains untracked.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-fresh-writer-merge \
  --out results/px1-pipe-fresh-writer-merge-<fresh-run>
python3 experiments/proto/archive/process-versions/pipe-fresh-writer-merge/extract.py \
  --run results/px1-pipe-fresh-writer-merge-<fresh-run> \
  --out experiments/proto/archive/process-versions/pipe-fresh-writer-merge/measurements.csv
```

Next question: does pipe polling report writable when a fresh small write
can merge but an entered writer still waits for a slot?
