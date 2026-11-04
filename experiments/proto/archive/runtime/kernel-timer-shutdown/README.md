# Kernel timer draining and shutdown

**Question:** which kernel timer removal operation prevents later rearm,
and which also waits for an already-running callback?

**Setup:** native Linux diagnostic module in four-vCPU KVM. Hold a timer
softirq callback on CPU 0, call removal on CPU 1, and release it from CPU 2
after a controlled 10 ms delay. The callback tries to rearm; after removal
and that callback's body complete, a later producer calls `mod_timer`.
Compare `timer_delete`, `timer_delete_sync`, `timer_shutdown` and
`timer_shutdown_sync`, six cases each. Code and payload stay valid throughout.

**Result:** 24 cases and 36 callback entries completed with retained tags.
Both deletion operations allowed the later arm and callback in 6/6 cases.
Both shutdown operations suppressed it in 6/6 cases. Only synchronous
operations waited for the running callback. Non-synchronous shutdown left
an active callback even though its stored function pointer was NULL.
Synchronous shutdown let the running callback rearm, then removed that
pending event and closed further rearm before returning.

**Cost:** non-synchronous calls took 0.080–0.110 us including clocks;
synchronous calls took 11.450–34.865 ms, including controlled release and
scheduling. These are not retirement bounds or ordinary call costs.

**What it teaches:** closing future rearm and draining current execution
are separate obligations. `mod_timer` returning zero does not distinguish
a newly armed timer from an ignored arm on a shutdown timer.
[Lesson](../../../../../archive/lessons/timer-lifetime-and-deadlines.md#px1-kernel-timer-drain-and-shutdown).

[Analysis](analysis.md) cites
[the retained compressed raw run](../../../../../results/px1-kernel-timer-shutdown-20261010a).
Adjacent [24-row CSV](measurements.csv) is 3,037 bytes. No serial repairs.
Existing image read in place; final shutdown and worker cleanup checked.
No whole-image batch, eBPF execution, migration or actual code reclamation.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/kernel-timer-shutdown \
  --out results/px1-kernel-timer-shutdown-REPEAT
python3 experiments/proto/archive/runtime/kernel-timer-shutdown/extract.py \
  results/px1-kernel-timer-shutdown-REPEAT --csv /tmp/timer-shutdown-REPEAT.csv
```

Publish every repeat's analysis and CSV before deleting raw output.

**Next question:** in a timer/workqueue cycle, does shutting down the timer
also release queued work's old code and data, or must that work be drained
separately before component retirement?
