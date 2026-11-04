# Copy recovery follows a new prefix mapping after two sleeps

**Question:** Can rebinding page zero to a new layout during the second
sleep make byte recovery complete the prefix from a different owner?

**Setup:** A native module and C++ client copy across a three-page mapping.
Page one's callback pins its original file, unlocks mmap and sleeps. Main
removes page one and discards page zero's translation. After a 10-ms wake,
page-zero recovery takes another original file pin, unlocks and sleeps.
Main removes both old mappings and replaces only page zero with a new file
and layout, leaving page one a hole. The replacement is nonresident or
prefaulted before another 10-ms wake. Two residency choices × seven unaligned
destinations × two prefixes × two copy APIs give 56 real KVM cases.

**Result:** All 56 cases passed. Both sleeping callbacks resumed against
the original reader, which had zero VMAs and only its second pin at the
later wake. Every final prefix contained `prefix - offset` old bytes and
`offset` replacement bytes. Each copy returned 64 uncopied bytes, followed
by ordinary zero padding or underscored sentinels. Recovery read 224 bytes
from replacements: 112 overwrote already stored old bytes; 112 filled
sentinels. Nonresident replacements added 28 new-layout native faults with
TRIED set. Prefaulted replacements had no later native entry and identical
copy bytes. All 112 objects, 336 pages, 224 VMA opens/closes and 112 explicit
pins balanced. Replacement mmap calls took 2.94–93.12 µs.

**What it teaches:** A sleeping callback's original file owner and the
mapping used by later address retry can differ safely. A file pin does not
freeze a user buffer's contents or address binding. Preserving Linux copy
behavior requires preserving its stores, partial progress and current
address lookup through both waits. This is native x86-64 behavior with
ERMS/FSRM absent; no component replacement or layout migration ran.

[Analysis](analysis.md), [56-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-second-rebind).
Raw: [`results/px1-mapping-copy-second-rebind-20261010a/`](../../../../../results/px1-mapping-copy-second-rebind-20261010a),
compressed, untracked and retained. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-second-rebind --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-second-rebind/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-second-rebind/measurements.csv
```

Next question: if the replacement page-zero fault itself drops the mmap
lock and sleeps with TRIED already set, can another address rebinding occur
before native byte recovery finally reads the prefix?
