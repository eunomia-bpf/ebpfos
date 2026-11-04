# Transfer stored completion state before the next wait

**Question.** Is an empty completion wait queue enough to reconstruct its
state during replacement, and can a Boolean readiness value replace its count?

**Setup.** A small native module creates zero, one or three `complete` tokens,
or calls `complete_all`. It optionally consumes one token before selecting
an unchanged completion, a replacement with the exact `done` value, a
replacement with Boolean `done`, or a freshly cleared replacement. Each
selection receives four real `wait_for_completion_timeout` calls. Four methods
× four initial states × optional consumption × 3/12 ms timeout × two repeats
give 128 actual KVM cases and 512 waits. No producer or waiter runs concurrently
with selection; both completion queues start empty.

**Result.** Exact copying matched the unchanged controls: 56 successful waits
per method. Boolean reconstruction had the same initial readiness in all
32 cases, but lost 36 successful later waits across 16 cases. Clearing state
lost 56 successes across 20 cases. `complete_all` remained at `UINT_MAX` after
four waits in all 16 unchanged/exact-copy cases; Boolean reconstruction
allowed only the first wait. Every timed-out call returned zero, every
successful call returned the full original timeout, and both queues were
empty after every case. Locked selection measured 70–240 ns, excluding
initialization and later waits; this is no ordinary-call benchmark.

**What it teaches.** An empty queue and a matching readiness predicate do
not preserve counted or persistent notifications. Native completion state
has behavior beyond one Boolean. This isolates stored state before future
waits; saved old producers, concurrent users, waiter transfer, BTF migration,
code retirement and compiled eBPF are untested. See [analysis](analysis.md),
[CSV](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-completion-state-transfer.md).

**Raw path.** `results/px1-completion-state-transfer-20261010a/` is retained
untracked and compressed. Analysis and the adjacent 102,372-byte CSV are
published together; the first build and KVM run succeeded.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/completion-state-transfer --out results/px1-completion-state-transfer-new
python3 experiments/proto/archive/runtime/completion-state-transfer/extract.py --run results/px1-completion-state-transfer-new --out /tmp/completion-state-transfer.csv
```

Next question: after exact copying, what happens when an already admitted
producer still signals the old completion while new waiters use the replacement?
