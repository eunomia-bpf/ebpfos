# Native copy recovery through a resident but unreadable prefix

**Question:** If mprotect makes the retained earlier source page unreadable
while the native copy fault sleeps, does recovery lose prefix progress while
the original mapping owners remain alive?

**Setup:** A small native module and C++ client copy across a page boundary.
Page zero is prefaulted. Page one's fault pins the original file, drops
mmap's read lock and sleeps. Main unmaps page one and records the blocked
destination, then applies PROT_READ or PROT_NONE to the surviving page zero.
It records edge permissions from /proc/self/maps, residency from mincore and
another destination snapshot before a 10-ms wake timer. After native retry
and short-copy completion, main restores read permission, verifies the
original bytes and finally unmaps both edges. Two permission modes × eight
alignments × two prefixes × two copy APIs give 64 real KVM cases.

**Result:** All 64 cases passed. For destination offset d modulo eight,
readable controls returned 64 uncopied bytes; PROT_NONE returned 64+d.
Page zero stayed mapped and resident in every case, and two VMAs retained
the original reader after callback return. Ordinary copy_from_user zeroed
its remainder, erasing d earlier stores in unaligned 8-byte-prefix protected
cases. __copy_from_user kept those stores beyond reported progress. Restoring
permission preserved the source and the completed copy result. All 64
objects, 192 pages, 192 VMA opens/closes and 64 explicit pins balanced.
PROT_NONE syscalls took 6.29–14.02 µs; restoring read took 2.57–12.39 µs.

**What it teaches:** Residency, read permission, copy progress and retained
file ownership are separate facts. Denying access can stop native prefix
recovery without removing mapping owners or retiring original methods.
This is bounded native x86-64 behavior with ERMS/FSRM absent; no component
replacement or compiler lowering was tested.

[Analysis](analysis.md), [64-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-prefix-protection).
Raw: [`results/px1-mapping-copy-prefix-protection-20261010a/`](../../../../../results/px1-mapping-copy-prefix-protection-20261010a),
compressed, untracked and retained. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-prefix-protection --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-prefix-protection/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-prefix-protection/measurements.csv
```

Next question: does discarding the earlier page's resident translation with
MADV_DONTNEED while the callback sleeps make native recovery invoke another
original fault to finish its prefix?
