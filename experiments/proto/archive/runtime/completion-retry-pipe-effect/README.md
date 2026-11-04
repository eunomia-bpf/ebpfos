# Retrying a stale completed request duplicates its pipe output

**Question.** Can a consumer retry after a redirected completion leaves its
copied status “in progress,” even though the old producer already committed
the request's side effect?

**Setup.** A native producer captures the original request before replacement.
It writes one or seven identical bytes to a real Linux pipe, records success
on its chosen request, and signals a native completion. A parked consumer uses
the selected request and retries the same pipe write only if its first observed
status remains `-EINPROGRESS`. Three methods (unchanged, completion-only redirect,
whole-request reload) × two lengths × two byte values × `complete`/`complete_all`
× two repeats give 48 actual KVM cases. A C++ client drains each fresh pipe to
EOF after both kernel threads join and records its complete received byte string.

**Result.** All 48 notifications arrived and all 48 selected requests ended
with status 0 and the expected result length. Every completion-only case still
retried: all 16 pipes contained two identical copies. Both control methods
produced one copy in all 32 cases. Across the matrix the receiver saw 256 bytes,
including 64 duplicate bytes, versus 192 bytes for one effect per request.
Every completion queue was empty after joins. Locked copy/publication measured
80–540 ns, excluding initialization and thread handoffs; no general switching
cost follows.

**What it teaches.** Repairing the final result with a retry can hide a repeated,
already completed OS effect. Full pipe history distinguishes that from correct
final status. This uses a deliberately chosen retry rule, not a claim that
Linux automatically retries these requests. Partial I/O, cancellation, deduplication,
rollback, BTF migration, reclamation and compiled eBPF remain untested. See
[analysis](analysis.md), [CSV](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-completion-retry-pipe-effect.md).

**Raw path.** `results/px1-completion-retry-pipe-effect-20261010a/` is retained
untracked and compressed. The first build and KVM run succeeded. Analysis and
the adjacent 15,852-byte CSV retain all case data and two explicitly recorded
serial-message reassemblies; raw is unchanged.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/completion-retry-pipe-effect --out results/px1-completion-retry-pipe-effect-new
python3 experiments/proto/archive/runtime/completion-retry-pipe-effect/extract.py --run results/px1-completion-retry-pipe-effect-new --out /tmp/completion-retry-pipe-effect.csv
```

Next question: if cancellation drains an old work item after its pipe write
but before it reports completion, does the cancellation result justify retrying?
