# A restarted read looks up the descriptor again

**Question:** If a signal handler replaces a sleeping reader's fd with `dup2`,
does `SA_RESTART` enter the replacement object rather than the original object?

**Setup:** One native ring and one linear pipe-like object, each with its own
operations/layout/wait queue, exist before fork. A child sleeps reading the old
object. Its `SIGUSR1` handler either leaves the fd alone or replaces it with the
other reader using `dup2`; both policies use `SA_RESTART`. Compare six cases per
original layout and policy in real four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. Write distinct bytes to the unselected
object first, then selected data; close the unselected writer first, then the
selected writer. Retain both objects until all operations and checks finish.

**Result:** All 24 cases passed. All 12 replacements restarted into the other
object: the old object had one interrupted entry and no waiter, and the new
object had one new entry and waiter. Controls re-entered the old object.
Unselected writes/closes did not complete the reader during 30 ms observations;
selected writes/last closes returned correct data/EOF. All unselected bytes
remained available to drain. Handler replacement took 1.430–2.740 us. All 48
objects were freed with no wrong-layout accesses; module unload succeeded.

**What it teaches:** A numeric fd is looked up again at syscall restart.
Pinning the original object across the user handler and automatic restart would
change Linux behavior when that handler rebinds the fd. Each individual kernel
attempt still uses its selected object's operations and wait queue. This is a
bounded native device with diagnostic creation selectors, not a kernel-view
runtime, actual code replacement, migration or compiled eBPF test.

[Analysis](analysis.md), [24-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-pipe-restart-fd-rebind.md).
Raw: [`results/px1-pipe-restart-fd-rebind-20261010a/`](../../../../../results/px1-pipe-restart-fd-rebind-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/pipe-restart-fd-rebind --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/pipe-restart-fd-rebind/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/pipe-restart-fd-rebind/measurements.csv
```

Next question: if another thread replaces this fd while a read stays blocked
without a signal, does that entered read finish on the old object while the
next read selects the replacement?
