# Permission restoration leaves split mapping owners alive

**Question:** Does splitting one mapping with mprotect create additional file
owners, leaving original fault and close methods alive after one part unmaps?

**Setup:** One native reader owns three pages with ring or linear layouts,
including distinct page ordinals and payloads. Map them read-only and shared,
leave them untouched or prefault all three, and close the reader descriptor.
Protect the middle page with `PROT_NONE`, then restore `PROT_READ`. Unmap one
part, hold for 30 ms, validate the remaining pages and a kernel-writer update,
unmap another part, hold and validate the last page, then unmap it. Both
layouts, all six unmap orders and both page states run twice: 48 KVM cases.

**Result:** All 48 passed. Splitting took 3.550–16.140 µs and added two mapping
holders. Restoring permissions took 0.680–1.140 µs and left all three holders.
Partial unmaps left two then one, retaining the reader and original methods.
All surviving page ordinals, layout fields and payloads matched; untouched
survivors invoked two original faults after descriptor removal. Final unmap
took 11.710–113.160 µs and allowed reader release with zero holders and three
close callbacks. All 48 objects and 144 pages were freed; unload succeeded.

**What it teaches:** Mapping effects can multiply within one task. Reversing
a permission change need not reverse the VMA split: these retained close
hooks prevent merging. A ledger must follow each surviving VMA and its file,
not just the original mmap call or descriptor. This native diagnostic runs
no eBPF or replacement and does not prove frame quiescence.

[Analysis](analysis.md), [48-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/px1-mapping-split-owners.md).
Raw: [`results/px1-mapping-split-owners-20261010a/`](../../../../../results/px1-mapping-split-owners-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-split-owners --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-split-owners/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-split-owners/measurements.csv
```

Next question: does mremap move an original file mapping without releasing its
reader or changing the offsets used by later faults?
