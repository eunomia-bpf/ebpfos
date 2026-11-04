# A delivered notification can describe the wrong result object

**Question.** If an admitted producer writes through its saved old request
pointer but redirects its completion to the replacement, does the new waiter
receive the produced result?

**Setup.** A native request has a completion, 64-bit result, sequence and
status. A producer captures its original pointer and parks on a separate gate.
The controller optionally copies the request's semantic fields into an
initialized replacement and publishes it. A consumer selects that object and
parks in a real completion wait. Three methods (unchanged, redirect completion
only, reload the whole request before writing) × two initial results × success/
`-EIO` producer outcome × `complete`/`complete_all` × two repeats give 48 KVM
cases. Result writes precede the signal in every case.

**Result.** All 48 waits received the notification. All 16 completion-only
redirects nevertheless read the copied result, sequence 23 and `-EINPROGRESS`
status, while the original object held the produced result, sequence 24 and
actual success/error status. The unchanged and whole-request reload controls
returned all 32 correct result sets. Every queue was empty after joins. Locked
copy/publication measured 80–500 ns, excluding initialization, threads and
waits; this establishes no general switching cost.

**What it teaches.** Delivering the completion does not transfer the associated
result writes. Native synchronization can order the writes while the consumer
still reads a different object. Explicit whole-request reload worked in this
controlled setup; arbitrary old frames, concurrent publication, side-effect
retry, BTF migration, reclamation and compiled eBPF remain untested. See
[analysis](analysis.md), [CSV](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-completion-result-owner.md).

**Raw path.** `results/px1-completion-result-owner-20261010a/` remains untracked
and compressed. The first build and KVM run succeeded; analysis and the adjacent
15,582-byte CSV are published together before any raw deletion.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/completion-result-owner --out results/px1-completion-result-owner-new
python3 experiments/proto/archive/runtime/completion-result-owner/extract.py --run results/px1-completion-result-owner-new --out /tmp/completion-result-owner.csv
```

Next question: if a consumer retries after a redirected notification leaves
its copied status at “in progress,” can it duplicate a side effect already
committed by the old producer?
