# User join versus a sleeping exit callback

**Question.** Does joining a user thread, followed by an ordinary RCU grace
period, establish that its kernel exit callbacks have finished?

**Setup.** A C++ thread unshares its file table, opens a native test file,
waits for a one-byte trigger, and returns without closing that file. Its
real native final file-release callback either returns immediately or sleeps
on a private wait queue. The parent joins the user thread, runs
`synchronize_rcu()`, holds for 3/20 ms, releases the callback, observes final
task switch-out and runs another grace period. Two four-vCPU KVM guests,
24 cases each; the first run is retained with a corrected observation-order
limitation. All code remains resident.

**Result.** The corrected guest passes all 24 cases. In all 12 paused cases,
join and the first grace period finish while the exit callback remains
asleep, with its original wait entry and function. Nine post-join snapshots
precede the callback's eventual start timestamp. After opening the gate,
all callbacks finish; every terminal observation reads `TASK_DEAD` before
acquiring `on_cpu=0`, and the second grace period completes. Paused
join-to-callback-return samples span 11.13–143.00 ms, including deliberate
waiting and native grace-period work.

**What it teaches.** User completion and RCU reader quiescence do not drain
an exit callback that is outside an RCU read critical section. Function
replacement must account for that execution and its stored registrations.
The terminal observation establishes this worker's exit callback frame has
finished; it does not drain every later scheduler action or queued callback.
No eBPF admission, component replacement or code retirement is exercised.

**Evidence.** [Analysis](analysis.md), [57-record CSV](measurements.csv),
[extended lesson](../../../../../archive/lessons/px1-user-thread-join-kernel-exit.md).
Raw `results/px1-user-join-exit-release-20261010a/` and
`results/px1-user-join-exit-release-20261010b/` retain 14 gzip files,
68,562 bytes total, including the first source and its scope withdrawal.

Run this small prototype from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/user-join-exit-release \
  --out results/px1-user-join-exit-release-<unique-run>
```

[extract.py](extract.py) reproduces the published CSV from both saved runs:

```sh
python3 experiments/proto/archive/runtime/user-join-exit-release/extract.py \
  --first-run results/px1-user-join-exit-release-20261010a \
  --run results/px1-user-join-exit-release-20261010b \
  --out experiments/proto/archive/runtime/user-join-exit-release/measurements.csv
```

Its exact console repairs and first-run label describe these saved runs;
inspect a new console before adapting extraction. Publish its analysis and
small CSV before deleting raw.

**Next question.** Does final task exit plus `synchronize_rcu()` drain an
RCU callback queued by the file release, or is a callback barrier required?
