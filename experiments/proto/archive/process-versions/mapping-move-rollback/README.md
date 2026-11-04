# Source rollback does not restore a fixed destination

**Question:** When a driver's mremap callback fails after page-table movement,
which source and destination owners survive, and is a pre-existing fixed
destination mapping restored?

**Setup:** Map a native reader's three pages read-only and shared. Use either
an unused reserved destination or another reader's three-page mapping there.
Leave pages untouched or prefault them, then close both reader descriptors.
The source's original mremap callback records its destination layout, offset
and size and returns EIO. Attempt equal-size fixed moves, with and without
MREMAP_DONTUNMAP. Inspect both readers, check the destination hole, validate
source pages and a writer update, hold the source and finally unmap it.
Two source layouts, two page states, two destination states, two directions
and two move modes give 32 native KVM cases.

**Result:** All 32 passed. Failed moves took 4.480–20.720 µs. Every source
retained one VMA, its original pages/methods and restored warm translations;
the temporary destination closed. All 16 occupied destinations lost their
previous mapping and released its reader despite EIO. mincore reported
ENOMEM at every destination. All 3,072 source update bytes matched; all 64
objects and 192 pages were freed after cleanup.

**What it teaches:** Source restoration is narrower than undoing every effect
of a failed syscall. Fixed-destination removal happened before the failing
callback and was not undone. A replacement transaction needs an undo plan
for each affected owner; a returned error alone cannot supply it. This is a
native diagnostic, with no eBPF replacement or frame-quiescence proof.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-move-rollback.md).
Raw: [`results/px1-mapping-move-rollback-20261010a/`](../../../../../results/px1-mapping-move-rollback-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-move-rollback --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-move-rollback/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-move-rollback/measurements.csv
```

Next question: if a failing mremap callback queues work before returning EIO,
does temporary VMA cleanup cancel it, or can that work run after the
destination VMA has closed?
