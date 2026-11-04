# Native copy recovery after its retained source prefix changes

**Question:** If the earlier source page changes while a native user-copy
fault sleeps, does recovery combine bytes from before and after that change
while reporting the entire earlier prefix copied?

**Setup:** A small native module and C++ client copy across a page boundary.
Page zero is prefaulted. The page-one callback pins its original file, drops
mmap's read lock and sleeps. Main unmaps page one and records the blocked
destination. In half the cases, a native writer changes all 8/32 source-prefix
bytes through the module's own page allocation. Main verifies those bytes,
records the destination again, then arms a 10-ms release timer. The callback
returns VM_FAULT_RETRY; native copy recovery encounters the page-one hole.
Unchanged/changed source × eight destination alignments × two prefix lengths
× copy_from_user/__copy_from_user give 64 real KVM cases.

**Result:** All 64 cases passed and all copies returned 64 uncopied bytes.
For prefix p and destination offset d modulo eight, changed-source cases
retained p−d earlier bytes followed by d changed bytes. All 28 unaligned
changed-source cases had mixed prefixes; four aligned cases retained only
earlier bytes. With p=8, recovery overwrote d earlier stores, 56 bytes across
both APIs. With p=32, it filled d previously untouched bytes. Ordinary
copy_from_user zeroed the following 64 bytes; __copy_from_user left them
sentinel. All three destination snapshots, source observations and remaining
counts are retained. All 64 objects, 192 pages, 192 VMA opens/closes and
64 explicit file pins balanced. Source-update bodies took 80–300 ns;
full update ioctls took 570–860 ns in this instrumented guest.

**What it teaches:** A native retry can reread only part of an earlier prefix,
including bytes already stored, while preserving the rest. Replaying the
whole entry against the changed source would read different prefix bytes.
An earlier stored prefix and a returned copied count do not define restart
semantics. This is native x86-64 behavior with ERMS/FSRM absent, with no
component replacement or compiler lowering tested.

[Analysis](analysis.md), [64-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-prefix-mutation).
Raw: [`results/px1-mapping-copy-prefix-mutation-20261010a/`](../../../../../results/px1-mapping-copy-prefix-mutation-20261010a),
compressed, untracked and retained. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-prefix-mutation --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/measurements.csv
```

Next question: if mprotect makes the retained earlier page unreadable while
the fault sleeps, does recovery lose prefix progress while the original
mapping owners remain alive?
