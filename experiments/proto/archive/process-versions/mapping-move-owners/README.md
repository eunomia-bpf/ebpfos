# Moving a mapping retains its original file and methods

**Question:** Does mremap move an original file mapping without releasing its
reader or changing the offsets used by later faults?

**Setup:** Map one native reader's three pages read-only and shared inside an
application-owned address reservation. Leave them untouched or prefault all
three, then close the reader descriptor. Move the whole mapping or its first,
middle or last page to a reserved destination below or above the source.
Confirm the source range is vacated, call munmap on that old range and inspect
owners. Hold, validate original pages and a kernel-writer update, remove source
remnants, hold again and unmap the destination. Both layouts, four ranges,
two page states and two directions give 32 KVM cases.

**Result:** All 32 passed. Moves took 6.650–158.320 µs and preserved the reader.
Whole, edge-page and middle-page moves left one, two and three VMA holders.
All stale-source munmaps returned success in 0.410–1.860 µs without releasing
any holder. Untouched pages invoked original faults with preserved offsets;
prefaulted pages needed no new fault. All layout fields, page ordinals and
3,072 updated payload bytes matched. Destination unmap took 8.640–82.480 µs
and released the last reader. All 32 objects and 96 pages were freed.

**What it teaches:** Moving a mapping transfers its retained methods and may
split source ownership. A successful unmap at the remembered source address
can remove nothing. A ledger must follow the moved VMA and remaining parts.
This native diagnostic runs no eBPF or replacement and proves no frame quiescence.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-move-owners.md).
Raw: [`results/px1-mapping-move-owners-20261010a/`](../../../../../results/px1-mapping-move-owners-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-move-owners --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-move-owners/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-move-owners/measurements.csv
```

Next question: with MREMAP_DONTUNMAP allowed by the file mapping, do source
and destination retain separate owners and refault the same original pages?
