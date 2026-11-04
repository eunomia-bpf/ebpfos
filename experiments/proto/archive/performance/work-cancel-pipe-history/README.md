# Cancelling pending work does not erase its earlier pipe output

**Question.** If cancellation joins an old work item before or after its pipe
write, does its return value justify retrying the logical request?

**Setup.** A native Linux module uses an ordered workqueue and a real pipe.
Four phases hold the first invocation pending, running before its write,
running after its write but before reporting success, or already completed
with a pending retry of the same request. Cancellation runs in a separate
kernel thread. Two retry rules use either the cancellation Boolean or the
retained write result. Four phases × two rules × one/seven bytes × A/Z ×
3/20 ms holds × two repeats give 128 KVM cases. A C++ client reads each fresh
pipe through EOF after the native joins and records the complete byte string.

**Result.** Cancellation returned true in all 64 pending cases and false in
all 64 running cases. Running cancellation waited 3.27108–3.58601 ms or
20.38816–20.74891 ms through the configured hold, including scheduling.
In all 16 completed-write cases using the Boolean-only rule, cancelling the
pending retry returned true and another retry duplicated the already written
payload. The retained-result rule kept one copy in all 64 cases. All 128 final
results reported success, while the receiver observed 64 duplicate bytes.

**What it teaches.** Native cancellation removes a pending invocation and
joins an entered body; its Boolean does not describe a logical request's
earlier output. A correct final result can hide duplication. The retained-result
control uses known progress for this small fixture, not a general retry or
rollback implementation. No eBPF compilation, replacement or reclamation is
tested. See [analysis](analysis.md), [CSV](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-work-cancel-pipe-history.md).

**Raw path.** `results/px1-work-cancel-pipe-history-20261010a/` retains five
compressed files totaling 25,647 bytes. The first build and KVM run passed.
The adjacent 31,916-byte CSV includes every case, result totals and one exact
serial reassembly; the raw console remains unchanged. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/performance/work-cancel-pipe-history --out results/px1-work-cancel-pipe-history-new
python3 experiments/proto/archive/performance/work-cancel-pipe-history/extract.py --run results/px1-work-cancel-pipe-history-new --out /tmp/work-cancel-pipe-history.csv
```

Next question: after a reader consumes a successful pipe write, can restoring
the component's earlier request state make rollback externally invisible?
