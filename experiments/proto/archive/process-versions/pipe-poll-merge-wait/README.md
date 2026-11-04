# A sleeping pipe poll versus a fresh merge

**Question.** Does an actual sleeping poll caller wake when a fresh small
write merges into a full pipe without freeing a buffer slot?

**Setup.** One four-vCPU native KVM guest, 24 cases: last-buffer lengths
1/7/4096 bytes, fresh writes 1/7, holds 3/20 ms, two repetitions. Fill a
two-slot pipe with a 4096-byte prefix and the last buffer. A C++ thread polls
the original writer for `POLLOUT|POLLWRNORM` with a 2000 ms timeout. Observe
its real native registration and sleeping task before a distinct nonblocking
writer attempts D. Observe again after D and the hold. Read the prefix to
free a slot, join the poll caller and verify the complete history through EOF.
There is no competing writer or observer modification of pipe/wait state.

**Result.** All 16 small-buffer writes append successfully while poll remains
asleep; eight full-page controls return `EAGAIN`. All 24 waits retain the
same entry, callback and private poll state through their holds. Every poll
returns once with writable mask 260 after the read. All 131,200 bytes match
through 24 EOFs. Read-to-poll-return samples span 36,570–87,760 ns; the
clock warning and scheduling preclude a bound.

**What it teaches.** A successful merge need not notify a writable poll
consumer: append space, slot readiness and notification are separate source
behaviors. A further observation is that four post-join snapshots sample
the task's `on_cpu` field as 1. User thread joining and kernel exit
quiescence must be distinguished; sampled fields do not locate execution.
Native code remains resident, without eBPF admission or component replacement.

**Evidence.** [Analysis](analysis.md), [31-record CSV](measurements.csv),
[extended readiness lesson](../../../../../archive/lessons/px1-pipe-poll-slot-readiness.md)
and [user-join lesson](../../../../../archive/lessons/px1-user-thread-join-kernel-exit.md).
Raw `results/px1-pipe-poll-merge-wait-20261010a/` retains six gzip files
(25,666 bytes), including all three exact inserted clock messages.

Run only this small prototype from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-poll-merge-wait \
  --out results/px1-pipe-poll-merge-wait-<unique-run>
```

[extract.py](extract.py) extracts the saved run with its exact console
fragments. Inspect a new run's complete console before adapting those
fragments; publish its analysis and CSV before retiring raw.

**Next question.** How does user thread join compare with observing the
native task's final exit and a subsequent RCU grace period?
