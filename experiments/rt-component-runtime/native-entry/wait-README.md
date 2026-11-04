# Four independently switched BusyBox components

`--busybox-wait` adds original `pid_child_should_wake` to the twelve entries
already published in three components. Its two compiled versions operate on
actual Linux wait options and task objects. The existing compiled C runtime
loads, binds, switches, waits for old calls and removes its fourth independent
registration set. Each switch checks that the three other journals are unchanged.

Separate native/compiled KVM passes 230 current checks. A fresh preceding
twelve-entry mode passes 181.

The new BusyBox workload retains one selected child's exit status 3 while
other children exit. Separate native Linux checks the same output.
The controller additionally exercises all-child, PID and process-group wait
selection with unselected exits, observes status without consuming it, reaps
it once, then checks ECHILD on a second attempt. Eight old compiled calls are
held across switches;
both true and false predicate results must occur in both versions. Independent
waiting processes and separate publisher, held-child, observer and waiter
CPUs let the test observe UPDATING before explicitly releasing each call.
Bounded-loop expiry fails the test; component-owned maps stay protected.

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-wait \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/rt-wait-entry
python3 experiments/rt-component-runtime/native-entry/extract_wait.py \
  --run results/rt-wait-entry --out /tmp/rt-wait-tables
```

[Analysis](wait-analysis.md) and [checks](../../../archive/experiments/rt-component-runtime/native-entry/wait-data/checks.csv) distinguish
actual entry replacement, current regressions and saved historical extracts.
One ELF object per component/version contains its entry and member subprograms.
The source predicate is a closed read-only leaf; it needs no native kfunc call
or new compiler rule. Its layout is unchanged. Source registration inventories,
complete compiled object preparation, all-user layout migration and physical
code reclamation remain open. Instrumented workload times do not establish
zero cost on ordinary calls.
