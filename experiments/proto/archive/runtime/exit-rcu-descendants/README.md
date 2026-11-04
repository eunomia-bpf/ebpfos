# RCU callbacks produced by task exit

**Question.** Do final task exit and `synchronize_rcu()` drain an RCU
callback queued by the exit path? Does one `rcu_barrier()` also drain
callbacks that produce descendants?

**Setup.** A C++ thread unshares its file table and leaves a test file open
when it returns. Its real native final file-release callback queues a chain
of 1/2/4 ordinary `call_rcu` callbacks. Each callback queues its successor.
The parent joins, observes final task switch-out, runs a grace period,
holds 0/3/20 ms, then measures a first callback barrier and drains the
finite chain. One four-vCPU native KVM guest, four repeats, 36 cases.

**Result.** All 36 cases and 84 callbacks pass. Every root callback starts
after the measured grace period, despite being queued before it began.
The first barrier leaves descendants pending in 16 cases; 30 callbacks
start after it returns. All chains finish after 2–5 barriers, including
an extra barrier after observing the last return marker.

**What it teaches.** Task exit, reader quiescence and callback completion
are different boundaries. A callback barrier does not close future
registrations from a callback producer. Retirement needs to stop or account
for those producers and drain the resulting work. The bounded native chain
does not implement component switching or establish general drain liveness.

**Evidence.** [Analysis](analysis.md), [50-record CSV](measurements.csv),
[extended effect-ledger lesson](../../../../../archive/lessons/effect-ledger-retirement.md).
Raw `results/px1-exit-rcu-descendants-20261010a/` retains the failed host
build; `results/px1-exit-rcu-descendants-20261010b/` retains the successful
guest. Eleven gzip files total 39,581 bytes. The initial private function
name `barrier` collided with Linux's macro; only its name and calls changed.

Run only this small prototype from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/exit-rcu-descendants \
  --out results/px1-exit-rcu-descendants-<unique-run>
```

Reproduce the published extraction:

```sh
python3 experiments/proto/archive/runtime/exit-rcu-descendants/extract.py \
  --failed-run results/px1-exit-rcu-descendants-20261010a \
  --run results/px1-exit-rcu-descendants-20261010b \
  --out experiments/proto/archive/runtime/exit-rcu-descendants/measurements.csv
```

The exact serial repair describes the saved console; inspect a new run
before adapting extraction. Publish its analysis and CSV before raw deletion.

**Next question.** When an RCU callback queues sleeping work that rearms a
timer, which shutdown order closes all producers and prevents rearming?
