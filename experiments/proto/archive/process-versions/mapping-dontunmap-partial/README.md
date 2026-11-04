# Moving the middle page and retaining its source

**Question:** Does MREMAP_DONTUNMAP of just the middle file page retain the
source's three-page owner plus a new one-page owner, with correct fault
offsets and independent lifetimes through partial unmaps?

**Setup:** Map a native reader's three original pages read-only and shared.
Leave them untouched or prefault all three; close the reader descriptor.
Move the middle page with MREMAP_MAYMOVE | MREMAP_FIXED | MREMAP_DONTUNMAP.
Validate destination and source, update original pages through the writer,
then unmap the source middle. Remove the two source fragments and destination
in all six orders, holding the last one before removal. Two original layouts,
two page states, two destination directions and six orders give 48 KVM cases.

**Result:** All 48 passed. Moves took 4.080–78.490 µs and left two owners,
two opens and no close. Warm destination access added no fault. The source
middle refaulted through original methods; final per-page counts were 1/2/1.
Source-middle unmap took 3.340–10.150 µs and left three holders, four opens
and one close. Every remaining address saw its original fields and updated
bytes. Last unmap took 8.630–79.700 µs and released the reader. All 48 objects
and 144 pages were freed.

**What it teaches:** A partial translation move adds an owner without splitting
the retained source. A later partial unmap can increase the surviving VMA
count. A ledger must follow both the new mapping and the source fragments,
with their original offsets and methods. This is a native diagnostic, with
no eBPF replacement or frame-quiescence proof.

[Analysis](analysis.md), [48-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-dontunmap-partial.md).
Raw: [`results/px1-mapping-dontunmap-partial-20261010a/`](../../../../../results/px1-mapping-dontunmap-partial-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-dontunmap-partial --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-dontunmap-partial/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-dontunmap-partial/measurements.csv
```

Next question: when a driver's mremap callback fails after page-table movement,
which source and destination owners survive, and is a pre-existing fixed
destination mapping restored?
