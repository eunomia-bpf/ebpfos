# A short user copy's byte count and destination history

**Question:** After a retry fault and removal of the original mapping, does
a failed native copy preserve its earlier stores or zero them, and does its
remaining-byte count describe all destination bytes already written?

**Setup:** A small native module and C++ client copy 72/96 bytes across a
source page boundary. Original page zero is prefaulted. The page-one fault
pins its file, drops mmap's read lock and sleeps. Main unmaps all three
source pages, confirms a hole, and records the blocked destination. No
replacement is installed. A 10-ms timer releases the original callback,
which validates its pinned file and returns VM_FAULT_RETRY. Eight destination
alignments × 8/32-byte prefix × ordinary copy_from_user or non-padding
__copy_from_user give 32 KVM cases. The latter's access_ok precondition is
checked. Both complete 96-byte snapshots and returned counts are recorded.

**Result:** All 32 fixture cases passed; every studied copy was short.
For destination offset d modulo eight, both APIs returned 64+d uncopied
bytes, reporting prefix−d copied bytes. Ordinary copy_from_user kept that
reported prefix and zeroed the rest of the request. In unaligned 8-byte-
prefix cases this erased d bytes already stored before the fault.
__copy_from_user left the blocked buffer unchanged: its 8-byte-prefix cases
kept all eight original bytes, including d bytes beyond reported progress;
its 32-byte-prefix cases kept 32−d. Outside-range sentinels stayed intact.
All 32 objects, 96 pages and 32 file pins were released. Native unmap bodies
took 6.46–345.88 µs.

**What it teaches:** A returned progress count, earlier stores and zero
padding are separate observations. Seven underscored-copy cases retained
original bytes beyond reported progress in this controlled unmap race;
ordinary padding hid them. Preserve both bytes and count when studying
component restart or lowering user copies. This is bounded native x86-64
behavior with ERMS/FSRM absent, not a general API promise, eBPF switch or
code-retirement result. Raw retains TSC diagnostics and timing outliers.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-short).
Raw: [`results/px1-mapping-copy-short-20261010a/`](../../../../../results/px1-mapping-copy-short-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-short --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-short/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-short/measurements.csv
```

Next question: if only the faulting page is unmapped while the earlier
page remains, can native exception recovery copy more of that earlier
prefix and reduce the returned uncopied count?
