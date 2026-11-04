# An RCU-unlinked node still has readers

Question: does unlinking a list/hlist node make it exclusively reconstructible,
and which of its pointer fields remain usable by an old RCU reader?

Setup: one native Linux KVM guest with four vCPUs. A reader pinned to CPU 0
retains the middle node under RCU while a sole updater on CPU 2 calls
`list_del_rcu`, `list_replace_rcu`, `hlist_del_rcu` or `hlist_replace_rcu`.
One policy keeps the old links; a confined negative control immediately runs
the corresponding `INIT_*` helper. Eight repetitions per combination, 64
cases. All nodes stay allocated; poison is observed but never dereferenced.

Result: all 32 retained-link cases preserve the old reader's tail while fresh
readers see the deletion/replacement. All 32 early-reset cases change that
tail: circular-list reset loops back to the old node; hlist reset ends at NULL.
The old backward field is poison in all retained-link cases, despite the
usable forward link. No callback has run at the held-reader snapshots; all
64 callbacks finish after release, and subsequent reconstruction checks pass.
Zero unexpected failures.

What it teaches: unlinked is not exclusive. The same old node can have an
RCU-readable forward field and an invalid poisoned backward field. A
construction/mutation phase cannot be inferred from absence in the published
list. U owns the checked phase and pointer-store model; this native prototype
grants no verifier admission or whole-image non-null fact.

[Analysis](analysis.md), [cases](cases.csv), [matrix](matrix.csv),
[summary](summary.csv), [guest](guest.csv).
Raw: `results/proto-rcu-unlinked-node-phases-20261011/`, compressed and retained.
No product change, whole-image batch or timing study.

```sh
python3 archive/experiments/proto/archive/typed-memory/rcu-unlinked-node-phases/run.py --out results/proto-rcu-unlinked-node-phases-new
python3 archive/experiments/proto/archive/typed-memory/rcu-unlinked-node-phases/extract.py --raw results/proto-rcu-unlinked-node-phases-new
```

The runner reuses the native image and archived headers named in `run.py`.
The extractor writes this directory's CSV files.
