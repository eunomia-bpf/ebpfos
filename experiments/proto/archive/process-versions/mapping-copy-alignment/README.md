# Destination alignment changes a resumed user copy's byte history

**Question:** Does the kernel destination's alignment change which original
bytes a native user copy retains after a retry fault and source-address reuse?

**Setup:** A small native module copies 72/96 bytes across a source page
boundary into an 8-byte-aligned allocation plus offset 0…7. Original page
zero is prefaulted. Its page-one fault pins the file, drops mmap's read lock
and sleeps. Main unmaps the original VMA, maps a distinct object with a
different layout at the same address, optionally prefaults it, and records
the blocked destination. A 10-ms timer releases the callback, which validates
its original file and returns VM_FAULT_RETRY. Eight destination alignments,
two prefix lengths and cold/warm replacement pages give 32 KVM cases.

**Result:** All 32 completed with zero uncopied bytes. For measured destination
offset d within an 8-byte word, each final buffer retained prefix−d original
bytes followed by 64+d replacement bytes. While blocked, 8-byte-prefix cases
held all eight original bytes; resumption overwrote their last d bytes.
32-byte-prefix cases held 32−d original bytes and untouched sentinels.
Aligned cold cases needed only a replacement page-one fault; unaligned cold
cases also faulted on page zero. Warm cases needed no additional fault.
Outside-range sentinels stayed intact. All 64 objects, 192 pages and 32 file
pins were released. Old native unmap bodies took 6.11–50.85 µs.

**What it teaches:** The earlier four-byte transition was one alignment's
result. Destination alignment can change the bytes retained after native
retry and the later source pages that fault. A blocked-copy snapshot cannot
be treated as an immutable completed prefix. This is bounded native x86-64
behavior with ERMS/FSRM disabled in the guest feature bitmap, not an eBPF
switch, layout migration or code retirement result. Raw retains TSC and
watchdog diagnostics; timing ranges are observations, not latency bounds.

[Analysis](analysis.md), [32-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-alignment).
Raw: [`results/px1-mapping-copy-alignment-20261010a/`](../../../../../results/px1-mapping-copy-alignment-20261010a),
retained compressed and untracked. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-alignment --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-alignment/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-alignment/measurements.csv
```

Next question: if no replacement mapping is installed, does a failed native
copy preserve its earlier stores or zero them, and how does its remaining
byte count relate to the blocked and final destinations?
