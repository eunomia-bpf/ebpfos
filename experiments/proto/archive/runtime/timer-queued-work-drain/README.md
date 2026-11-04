# A timer queues work that is already sleeping

**Question.** When a timer fires and queues another invocation of sleeping
work, do cancellation and flushing preserve the same effects at shutdown?

**Setup.** One four-vCPU native KVM guest, 16 cases: cancel/flush,
3/20 ms holds, four repeats. An RCU callback starts one work invocation,
which sleeps on a private gate. A real timer fires and queues the same work
again. Shut down the timer, start a native drain thread while the first work
still sleeps, observe the blocked drain, then release the gate and join it.

**Result.** All 16 cases pass. Each timer accepts a second queueing while
the first invocation sleeps. Cancellation removes it in all eight controls;
flushing executes it in all eight other cases. Both drain calls return true
and wait for the first invocation. All 24 executed work invocations attempt
rearming, which timer shutdown suppresses. Final known registrations are
inactive through the observation window, with zero body-overlap errors.

**What it teaches.** Running and pending work can coexist in one work item.
Cancelling queued work and completing it have different source effects;
a runtime cannot substitute one drain for the other without preserving
those effects. Completion markers, callback joins and final task exit remain
different boundaries. This native control retires no code and admits no eBPF.

**Evidence.** [Analysis](analysis.md), [24-record CSV](measurements.csv),
[extended effect-ledger lesson](../../../../../archive/lessons/effect-ledger-retirement.md).
Raw `results/px1-timer-queued-work-drain-20261010a/` retains six gzip files,
25,635 bytes, including all three exact inserted clock messages.

Run only this prototype from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/timer-queued-work-drain \
  --out results/px1-timer-queued-work-drain-<unique-run>
```

Reproduce the saved extraction:

```sh
python3 experiments/proto/archive/runtime/timer-queued-work-drain/extract.py \
  --run results/px1-timer-queued-work-drain-20261010a \
  --out experiments/proto/archive/runtime/timer-queued-work-drain/measurements.csv
```

The exact serial repairs describe this console; inspect a new run before
adapting extraction. Publish its analysis and small CSV before raw deletion.

**Next question.** If a work invocation has already consumed part of an
object update, which effects survive cancellation of its queued successor?
