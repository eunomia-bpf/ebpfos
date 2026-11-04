# A later copy-recovery fault can sleep with its own file pin

**Question:** Can page-zero copy recovery sleep after page one's callback
returns, then survive removal of its own mapping with a second file pin?

**Setup:** A native module and C++ client copy across a three-page mapping.
Page zero is prefaulted. Page one's callback pins the reader file, drops
mmap's read lock and sleeps. Main removes page one and discards page zero's
translation with MADV_DONTNEED. A 10-ms timer releases the first callback.
The later page-zero recovery callback takes its own pin, unlocks and sleeps.
Main removes page zero alone or both remaining mappings, then starts another
10-ms timer. The client records destination bytes, owners and faults before
cleanup. Two removal choices × seven unaligned destinations × two prefixes
× two copy APIs give 56 real KVM cases.

**Result:** All 56 cases passed. Both callbacks resumed against the original
reader and layout and returned VM_FAULT_RETRY. At the second wake, removing
both remaining mappings left zero VMAs and one reader-file reference: the
second pin. Removing page zero alone left one VMA and two references.
All copies returned `64 + alignment offset` uncopied bytes. Ordinary copies
zeroed that suffix, erasing 56 previously stored prefix bytes across the
8-byte-prefix cases. Underscored copies retained 56 such bytes beyond their
reported progress. Second-unmap bodies took 4.65–27.37 µs; bulk-copy ioctls
took 20.369390–21.126330 ms, including both deliberate waits. All 56 objects,
168 pages, 168 VMA opens/closes and 112 explicit pins balanced.

**What it teaches:** One native copy can enter two separately sleeping
callbacks. The second entered callback needs its own lifetime reference;
removing its VMA does not end it. Retaining its file owner does not restore
source access, and stored destination bytes differ from reported progress.
The native writer and module ownership kept code/data resident throughout;
this experiment measures wait and ownership behavior, not code replacement.

[Analysis](analysis.md), [56-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-double-fault).
Raw: [`results/px1-mapping-copy-double-fault-20261010a/`](../../../../../results/px1-mapping-copy-double-fault-20261010a),
compressed, untracked and retained. The existing kernel image was read in
place; temporary builds were removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-double-fault --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-double-fault/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-double-fault/measurements.csv
```

Next question: can rebinding page zero to a new layout during the second
sleep make byte recovery complete the prefix from a different owner?
