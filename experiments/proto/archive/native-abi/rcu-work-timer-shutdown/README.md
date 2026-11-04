# Closing RCU, sleeping work and timer producers

**Question.** When an RCU callback queues sleeping work that rearms a timer,
which drain prevents a future callback from remaining reachable?

**Setup.** One four-vCPU native KVM guest, 24 cases: three protocols,
3/20 ms holds and four repeats. An RCU callback queues work, which sleeps
on a private gate immediately before `mod_timer`. Compare timer deletion
and timer shutdown while that work sleeps; also shut down the timer before
queuing the RCU producer. Drain the RCU callback, open the gate, synchronously
cancel the work and inspect the timer. Expiry is 60 seconds ahead, so no
timer handler fires; this isolates rearming.

**Result.** All cases pass, with 24 RCU callbacks, 24 work invocations and
zero timer invocations. Deletion allows rearming in all eight controls,
leaving a pending timer after the work drain. Shutdown suppresses rearming
in the other 16 cases. Pre-shutdown does not prevent the later RCU callback
from starting work. Every rearm returns zero in both outcomes; pending state
and the function field distinguish them. Final cleanup removes every pending
timer and work invocation in the fixture.

**What it teaches.** Timer shutdown closes timer rearming, while RCU and
work still need their own drains. Consumer cancellation alone does not stop
future producers. The same `mod_timer` return value can accompany accepted
and suppressed rearming. This is a native registration control; code stays
resident, with no eBPF admission, component replacement or general drain proof.

**Evidence.** [Analysis](analysis.md), [31-record CSV](measurements.csv),
[extended effect-ledger lesson](../../../../../archive/lessons/effect-ledger-retirement.md).
Raw `results/px1-rcu-work-timer-shutdown-20261010a/` retains six gzip files,
28,581 bytes, including the complete console and exact inserted notice.

Run only this prototype from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/native-abi/rcu-work-timer-shutdown \
  --out results/px1-rcu-work-timer-shutdown-<unique-run>
```

Reproduce the saved extract:

```sh
python3 experiments/proto/archive/native-abi/rcu-work-timer-shutdown/extract.py \
  --run results/px1-rcu-work-timer-shutdown-20261010a \
  --out experiments/proto/archive/native-abi/rcu-work-timer-shutdown/measurements.csv
```

The exact serial repair describes this saved run; inspect new consoles
before adapting extraction. Publish their analysis and small CSV before
deleting raw.

**Next question.** What changes when the timer actually fires and queues
a second work invocation during shutdown?
