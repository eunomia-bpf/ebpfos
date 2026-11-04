# Rebinding a timer while its callback is executing

**Question.** When a component's timer entry is rebound, can an already-running
callback retain one version while the next firing uses the new version?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2 with KVM.
CPU 0 runs a real timer callback with two version-marked phases under RCU.
After phase one, it spins in a bounded diagnostic hold. CPU 1 publishes the
new operations bundle and waits for `synchronize_rcu`; a runnable helper on
CPU 2 releases the hold after a 10 ms deadline. The negative control reloads
the binding before phase two. Eight subsequent cases use the entry snapshot
for both phases. Fire the same timer again after each grace period to test
the new binding. Finally shut down the timer, clear its binding, stop helpers
and unload the module. A helper task reference covers its early exit.

**Result.** The negative control returned old phase `1` followed by new phase
`2`, despite RCU protection. All eight snapshot cases returned `1/1`; all
nine later firings returned `2/2`. No callback remained active immediately
after any grace period. Publication took 30–150 ns (median 40 ns); grace
periods took 14.14–28.79 ms (median 20.68 ms). Held callbacks lasted
10.71–18.32 ms. Cleanup left no pending timer, active callback or pointer in
the timer/binding; module unloading succeeded without kernel warnings.

**What it teaches.** RCU keeps code/data alive, but does not force successive
binding loads to choose the same version. Retaining one operations bundle
for the whole logical callback separates in-flight work from later firings.
The release mechanism must make progress independently of the timer being
held. Earlier `msleep(10)` helpers sometimes failed to release before the
250 ms watchdog; replacing that timer-dependent wait with a runnable deadline
loop completed this run. Timer migration was not traced, so the precise
cause of those delays remains unestablished.

This is a deliberately held, two-phase native diagnostic. The 250 ms hold
watchdog is a test limit; neither it nor these timings establish a production
latency bound. Both code bundles remain allocated throughout replacement.
It does not prove arbitrary callback discovery, zero-cost ordinary calls,
component unloading during replacement or eBPF admission.

**Raw.** `results/px1-timer-rebind-20261010d/`: `console.log.gz`,
`build.log.gz`, `compiler-qemu.txt.gz`, `commands.json`, `summary.txt` and
`analysis.json`. Existing kernel image was read in place. Earlier `a` passed
before explicit helper task ownership and the immediate post-grace sample;
`b` and `c` retain the sleeping-helper watchdog failures and raw load errors.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/runtime/timer-callback-rebind \
  --out results/px1-timer-rebind-new
```

Follow-up question: can queued work that captured an old-layout object be
rebound to new code without losing its registration's state version?
