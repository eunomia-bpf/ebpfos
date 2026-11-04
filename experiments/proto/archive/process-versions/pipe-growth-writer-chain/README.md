# Growth with several sleeping pipe writers

**Question.** How many already sleeping writers can one pipe growth release,
and which wait entries remain?

**Setup.** One native Linux KVM guest, four vCPUs/512 MiB. Fill a two-slot pipe
with two 4,096-byte pages. Start two or three kernel threads, each making one
real `kernel_write` of 1, 7 or 4,096 bytes. Park them in observed wait-queue
order, grow to four slots with `F_SETPIPE_SZ`, hold for 3/20 ms, then read one
original page and join every thread. Two repetitions give 24 cases. A native
observer records real wait entries, functions, task states and queued buffers;
it changes no pipe or wait metadata. Code remains resident.

**Result.** Growth completed exactly two writers in all 24 cases, without a
read. The third writer in 12 cases kept the same exclusive wait entry and
function, interruptible and off CPU, until a read freed one slot. Even the
1/7-byte writes used two separate added buffers: four occupied slots held
8,194/8,206 bytes. All 60 calls entered and returned once; all 278,688 bytes
matched the observed A/B/C ordering through 24 EOFs. Growth-to-first/second
return took 43,770–275,160 / 71,650–722,860 ns; read-to-third return took
34,640–120,210 ns. These are samples, with a clock watchdog notice retained.

**What it teaches.** Linux wakes an exclusive waiter after resize and a
resumed writer wakes another while space remains. The small-write merge
attempt precedes the wait loop; these already entered calls allocate distinct
buffers after waking. Preserve the source continuation, slot accounting and
wakeup order. Restarting at entry would retry a merge path the original call
has already passed. Observed queue order in this controlled setup establishes
no general fairness guarantee or compiled switching result. This extends the
[existing wake/recheck lesson](../../../../../archive/lessons/px1-sleeping-pipe-ring-resize.md).

**Raw path.** `results/px1-pipe-growth-writer-chain-20261010a/`, compressed and
untracked. [Analysis](analysis.md) and [29-record CSV](measurements.csv) retain
all observations and the two exact messages inserted into serial rows.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-growth-writer-chain \
  --out results/px1-pipe-growth-writer-chain-<fresh-run>
python3 experiments/proto/archive/process-versions/pipe-growth-writer-chain/extract.py \
  --run results/px1-pipe-growth-writer-chain-<fresh-run> \
  --out experiments/proto/archive/process-versions/pipe-growth-writer-chain/measurements.csv
```

Next question: can a fresh small write merge into the last buffer while an
older sleeping writer still waits for a free slot?
