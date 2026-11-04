# Leaving the source mapped retains two original owners

**Question:** With MREMAP_DONTUNMAP allowed by a file mapping, do source and
destination retain separate owners and refault the same original pages?

**Setup:** A native reader exposes three shared, read-only pages with distinct
original layouts and VMA methods. Remove VM_DONTEXPAND in this fixture; retain
VM_DONTDUMP. Close the reader descriptor, move the whole mapping with
MREMAP_MAYMOVE | MREMAP_FIXED | MREMAP_DONTUNMAP, then touch destination and
source in that order. Validate a writer update through both addresses, unmap
one, hold the other and unmap it. Two layouts, two page states, two destination
directions, two unmap orders and two repetitions give 32 native KVM cases.

**Result:** All 32 passed. Moves took 3.560–9.770 µs and left two VMA owners,
two opens and no closes. Warm destination pages needed no extra fault; all
source pages invoked their original fault methods again. Each original page
had two faults in total. Both mappings saw all 3,072 updated bytes, producing
6,144 matching byte observations. The first unmap retained the reader; the
last released it in 7.930–65.590 µs. All 32 objects and 96 pages were freed.

**What it teaches:** Moving page tables can add an owner while preserving a
source address that can still call original code. For this file mapping the
source refaults the same original pages. The effect ledger must retain both
VMA owners until their closes; descriptor closure and destination removal
alone cannot retire the original methods. This native diagnostic runs no eBPF
or component replacement and proves no frame quiescence.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-dontunmap-owners.md).
Raw: [`results/px1-mapping-dontunmap-owners-20261010a/`](../../../../../results/px1-mapping-dontunmap-owners-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-dontunmap-owners --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-dontunmap-owners/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-dontunmap-owners/measurements.csv
```

Next question: does MREMAP_DONTUNMAP of just the middle file page retain the
source's three-page owner plus a new one-page owner, with correct offsets
and independent lifetimes through partial unmaps?
