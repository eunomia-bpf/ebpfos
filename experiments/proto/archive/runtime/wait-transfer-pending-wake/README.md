# Preserve a notification recorded before the wait

**Question.** When a live wait entry moves to a replacement object and queue,
are its callback and task pointer enough to preserve an early notification?

**Setup.** A small native module parks one kernel thread on an unrelated
completion, then optionally calls native `woken_wake_function` through the old
wait queue. The notification cannot wake that unrelated sleep, but sets
`WQ_FLAG_WOKEN`. Before the thread enters native `wait_woken`, the controller
leaves the entry unchanged, transfers it with cleared flags, or transfers it
with the flags preserved. Three methods × notification/no notification ×
20/60 ms timeout × four repeats give 48 actual KVM cases.

**Result.** Clearing the bit lost all eight pending notifications: those waits
expired after 20.582570–20.940780 or 60.627780–60.750350 ms. Keeping the entry or
preserving its flags consumed all 16 pending notifications without sleeping;
the original timeout remained available. All 24 no-notification controls
expired. Callback and task pointer matched in every case; both queues were
empty after each join. Locked transfers measured 70–260 ns, excluding object
initialization and thread handoffs; this is an instrumented native diagnostic,
not an ordinary-call benchmark. The first run failed a cleanup assertion
because it mistook poisoned detached links for queue membership.

**What it teaches.** A registration can hold a pending event even when its
wake callback returns zero. Moving its pointers alone can change Linux wait
behavior. This tests a notification before `wait_woken`; concurrent migration,
an already sleeping `wait_woken` frame, code retirement and compiled eBPF are
unmeasured. See [analysis](analysis.md), [CSV](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-wait-transfer-pending-wake.md).

**Raw paths.** Failed `results/px1-wait-transfer-pending-wake-20261010a/`;
corrected `results/px1-wait-transfer-pending-wake-20261010b/`. Both are retained
untracked and compressed. Their analysis and key data are published together.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/wait-transfer-pending-wake --out results/px1-wait-transfer-pending-wake-new
python3 experiments/proto/archive/runtime/wait-transfer-pending-wake/extract.py --failed-run results/px1-wait-transfer-pending-wake-20261010a --run results/px1-wait-transfer-pending-wake-new --out /tmp/wait-transfer-pending-wake.csv
```

Next question: when a completion object is replaced before its next wait,
how do counted `complete` tokens and the persistent `complete_all` state
change what must be retained?
