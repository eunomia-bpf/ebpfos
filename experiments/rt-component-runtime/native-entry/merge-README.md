# Switch original VMA merge decisions under BusyBox

`--busybox-merge` extends the six-entry group with Linux's original
`can_vma_merge_left` and `can_vma_merge_right`. Their shared original helper,
`is_mergeable_anon_vma`, stays inside the component. Each version is one BPF
object, with eight published entries and direct calls to its local helpers.
The existing compiled C runtime loads, publishes, switches and removes it.

Separate native and compiled KVM runs pass 88 checks. Both predicates execute
from real BusyBox callers and exercise true and false results in both versions.
All 256 mapping split/merge cases match native Linux, including retained data
and misaligned-address errors. Eight switches with an old call in flight,
eight partial-update reversals and eight final inverses pass. A fresh six-entry
initial-publication regression passes 83 checks.

[Analysis](merge-analysis.md), [checks](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/checks.csv),
[mapping differential](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/merge-cases.csv), [timings](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/timings.csv),
[run scope](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/runs.csv).

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-merge \
  --out results/rt-vma-replay
python3 experiments/rt-component-runtime/native-entry/extract_setup.py --merge \
  --run results/rt-vma-replay \
  --regression results/rt-bootstrap-filesystem-regression-20261014-01 \
  --out /tmp/rt-vma-tables
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-bootstrap \
  --source-group results/rt-bootstrap-ledger-20261014-02/source.bc.gz \
  --out results/rt-vma-bootstrap-replay
```

The retained image/compiler prerequisites are the same as the preceding steps.
A replay may use `--source-group results/rt-busybox-vma-20261014-04/source.bc.gz`.
`merge_entries.c` compiles against the VMA entry's own generated BTF header;
its complete source prototype is checked before linking into the component.
Combining its type graph with the other entries in one C header had correctly
refused preparation. No type comparison or pointer check is relaxed.

Layouts remain unchanged. General source registrations, complete compiled
preparation and atomic all-user layout migration remain open.
