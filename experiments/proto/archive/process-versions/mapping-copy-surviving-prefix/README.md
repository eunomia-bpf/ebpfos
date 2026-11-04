# Short-copy recovery with a surviving source prefix

**Question:** When the faulting source page is removed during a sleeping
native user copy, does keeping the earlier page mapped let exception
recovery finish its prefix and reduce the returned uncopied count?

**Setup:** A small native module and C++ client compare removing all three
source pages with removing only the middle, faulting page. Page zero is
prefaulted. Its successor's fault pins the original file, drops mmap's read
lock and sleeps. Main removes the selected range, checks the hole and edge
mapping residency, snapshots the blocked destination and arms a 10-ms timer.
The original callback wakes and returns VM_FAULT_RETRY. Two removal shapes ×
eight destination alignments × 8/32-byte prefix × copy_from_user or
__copy_from_user give 64 real KVM cases. Both APIs' access_ok precondition
is checked. Each case records both complete 96-byte destination snapshots.

**Result:** All 64 cases passed and every copy was short. At destination
offset d modulo eight, whole-source removal returned 64+d uncopied bytes;
middle-page removal returned exactly 64, retaining the entire earlier
prefix. In the 32-byte-prefix cases, recovery added d original bytes after
wake. Ordinary copy_from_user zeroed the remaining request; __copy_from_user
left it sentinel. Partial removal split the original mapping into two edge
VMAs: the reader remained alive after callback completion and was released
only by final cleanup. All 64 objects, 192 pages, 128 VMA opens/closes and
64 explicit file pins were released. Native middle-page unmap bodies took
6.57–27.65 µs; whole-source bodies took 5.40–16.50 µs.

**What it teaches:** Native exception recovery can still access an earlier
source page after the sleeping fault returns. Removing the faulting page is
not the end of the copy, nor the end of the original mapping's ownership.
Keep returned counts, actual stores and surviving owners separate when
studying component restart. This is bounded native x86-64 behavior with
ERMS/FSRM absent; no eBPF component or code was replaced.

[Analysis](analysis.md), [64-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-surviving-prefix).
Raw: [`results/px1-mapping-copy-surviving-prefix-20261010a/`](../../../../../results/px1-mapping-copy-surviving-prefix-20261010a),
compressed, untracked and retained. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-surviving-prefix --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-surviving-prefix/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-surviving-prefix/measurements.csv
```

Next question: if the retained earlier page changes while the fault sleeps,
does recovery combine bytes from before and after that change while reporting
the entire prefix copied?
