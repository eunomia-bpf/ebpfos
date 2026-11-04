# Native copy recovery can enter the original fault method again

**Question:** Does discarding the earlier page's resident translation with
MADV_DONTNEED while the page-one callback sleeps make native recovery invoke
another original fault to finish its prefix?

**Setup:** A small native module and C++ client copy across a source-page
boundary. Page zero is prefaulted. Page one's fault pins its file, drops
mmap's read lock and sleeps. Main unmaps page one, applies MADV_NORMAL or
MADV_DONTNEED to the surviving page zero and records residency, permissions,
owners and the blocked destination before a 10-ms wake timer. After native
copy completion it records faults before any verification read, then checks
original source bytes and unmaps both edges. Two advice modes × eight
alignments × two prefixes × two copy APIs give 64 real KVM cases.

**Result:** All 64 cases passed; every copy returned 64 uncopied bytes.
MADV_DONTNEED removed page-zero residency while its readable VMA remained.
In 28 unaligned discarded cases, copy recovery invoked another original
page-zero fault and made it resident again. In four aligned discarded cases,
recovery left it nonresident; the later verification read added its fault.
Controls added no fault. Both advice modes retained the entire original
prefix, followed by ordinary zero padding or underscored sentinels. All 64
objects, 192 pages, 192 VMA opens/closes and 64 explicit pins balanced.
The 160 callbacks include 28 recovery faults and four verification faults.
MADV_DONTNEED syscalls took 3.34–9.49 µs.

**What it teaches:** Equal copy bytes and counts can hide different callback
entries. The original mapping's owners allow later recovery to enter its
methods after the first sleeping callback has ended. Discarding a translation
does not remove those owners. Separately count verification reads so they
cannot impersonate recovery. This is bounded native x86-64 behavior with
ERMS/FSRM absent; no component or code was replaced.

[Analysis](analysis.md), [64-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-prefix-refault).
Raw: [`results/px1-mapping-copy-prefix-refault-20261010a/`](../../../../../results/px1-mapping-copy-prefix-refault-20261010a),
compressed, untracked and retained. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-prefix-refault --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-prefix-refault/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-prefix-refault/measurements.csv
```

Next question: can the later page-zero recovery fault sleep and survive
removal of its own VMA with a second file pin?
