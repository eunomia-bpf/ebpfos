# Pipe slot readiness versus a fresh append

**Question.** Does Linux poll report writable when a fresh small pipe write
can merge while an older entered write still waits for a slot?

**Setup.** One four-vCPU native KVM guest, 24 cases: older writes of
1/7/4096 bytes, fresh writes of 1/7 bytes, 3/20 ms holds, two repetitions.
Fill two pipe slots, park three real `kernel_write` calls in observed exclusive
queue order, then grow to four slots. A/B finish; C remains asleep. Poll the
original blocking file and a distinct nonblocking file sharing that pipe,
attempt fresh D, and poll again. Read one page so C finishes, poll the full
ring again, then read the other original page and poll the free-slot control.
The module observes native buffers and waits; it changes no pipe metadata.

**Result.** All 72 polls of full rings returned zero ready descriptors,
including before and after 16 successful fresh appends. Eight full-page
controls returned `EAGAIN`. All 24 free-slot polls returned both descriptors
with `POLLOUT|POLLWRNORM`. C retained its original entry/function through
the hold, then finished its single call after the first read. All 72 older
writes returned once; all 295,168 bytes matched through 24 EOFs.

**What it teaches.** Poll's free-slot predicate differs from the fresh
write's earlier merge path and the entered writer's continuation. Lack of
`POLLOUT` does not establish that a particular small write cannot progress.
Preserve all three source behaviors during compilation or replacement.
Even zero-timeout poll sets native `poll_usage`; that state was recorded.
This is resident native code, without compiled switching or verifier credit.

**Evidence.** [Analysis](analysis.md), [32-record CSV](measurements.csv),
[readiness lesson](../../../../../archive/lessons/px1-pipe-poll-slot-readiness.md).
Raw: `results/px1-pipe-merge-poll-readiness-20261010a/`, ten gzip files
(38,230 bytes), retained. The analysis preserves the failed first extraction,
its unchanged diagnostic replay, a failed documentation check and two exact
serial insertions.

Run only this small prototype from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-merge-poll-readiness \
  --out results/px1-pipe-merge-poll-readiness-<unique-run>
```

[extract.py](extract.py) extracts the saved run with its two observed message
fragments. Inspect a new run's complete console before adapting those exact
fragments; publish its analysis and CSV before retiring raw data.

**Next question.** Does a blocking poll waiter remain asleep after a fresh
merge that makes progress without creating a free slot?
