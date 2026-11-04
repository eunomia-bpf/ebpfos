# An old producer signals the old completion after replacement

**Question.** Does exact completion-state copying preserve delivery when an
already admitted producer still holds the old object pointer?

**Setup.** A native kernel thread captures the original completion and blocks
on a separate gate. The controller optionally copies `done` into an initialized
replacement and publishes it. A consumer selects that object, consumes an
optional initial token, and parks in native `wait_for_completion_timeout`.
The controller verifies its actual queue membership and sleeping state before
releasing the producer. Three methods (unchanged, copy with saved producer,
copy with producer reloading the selected pointer) × initial 0/1 token ×
`complete`/`complete_all` × 40/100 ms timeout × two repeats give 48 KVM cases.

**Result.** All 16 saved-pointer producers after copying signaled the old
object, which had no waiter; all 16 new waiters expired. Ordinary signals left
old counts 1 or 2, and `complete_all` left the old count at `UINT_MAX`. The new
count remained zero. The signal finished 40.264320–105.159300 ms before timeout
return. Unchanged and reloaded-pointer controls delivered all 32 notifications.
All 24 initial tokens were consumed as expected, and both queues were empty
after joins. Locked copy/publication measured 90–1,020 ns, excluding thread
creation and wait handoffs; this supplies no general switching cost.

**What it teaches.** A faithful state snapshot does not redirect a future
operation through a saved pointer. Keeping an old completion alive preserves
its lifetime, but does not deliver its event to the replacement. Explicit
reload delivered here; arbitrary old frames, saved users, data migration,
code retirement and compiled eBPF remain untested. See [analysis](analysis.md),
[CSV](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-completion-old-producer.md).

**Raw path.** `results/px1-completion-old-producer-20261010a/` remains untracked
and compressed. The first build and KVM run succeeded; analysis and the adjacent
11,907-byte CSV are published together before any raw deletion.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/completion-old-producer --out results/px1-completion-old-producer-new
python3 experiments/proto/archive/runtime/completion-old-producer/extract.py --run results/px1-completion-old-producer-new --out /tmp/completion-old-producer.csv
```

Next question: if an old producer stores its result through the old object
pointer but reloads only the completion target, can the new waiter wake while
its replacement result remains stale?
