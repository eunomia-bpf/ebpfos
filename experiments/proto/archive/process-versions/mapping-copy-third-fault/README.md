# A fault with TRIED set can sleep and retry another mapping

**Question:** Can the replacement page-zero fault drop mmap's read lock and
sleep with TRIED already set, then survive another address rebinding before
native byte recovery reads the prefix?

**Setup:** A native module and C++ client copy across a three-page mapping.
Original page-one and later page-zero faults each pin their file, unlock and
sleep. Main removes their mappings and installs a nonresident second-layout
page zero. Its fault takes another pin, unlocks and sleeps with TRIED set.
Main removes it and either leaves a hole or binds a third file at the same
address. Three 10-ms timers release the waits. Two final mapping choices ×
seven offsets × two prefixes × two copy APIs give 56 real KVM cases.

**Result:** All 56 cases passed. Each third callback resumed against its own
second-layout file, with zero VMAs and its pin as the sole file reference.
Hole cases returned `64 + offset` uncopied bytes; rebound cases returned 64
and read 112 prefix bytes from the third owner. None came from the middle
owner. All blocked destination snapshots matched. Ordinary hole cases erased
28 stored bytes; underscored hole cases retained 28 beyond reported progress.
All 140 objects, 420 pages, 252 VMA opens/closes and 168 pins balanced.
Third-unmap bodies took 4.55–26.44 µs.

**What it teaches:** TRIED does not prohibit another legal retry or determine
its owner. Putting an original callback's final file pin also did not finish
its release: all 56 original reader releases remained pending during the
third sleep and ran 10.12–11.94 ms after the second callback's end marker.
Linux's deferred fput path explains this further dependency. Native writers
and module references kept code resident; no component retirement ran.

[Analysis](analysis.md), [56-row CSV](measurements.csv),
[lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-third-fault).
Raw: [`results/px1-mapping-copy-third-fault-20261010a/`](../../../../../results/px1-mapping-copy-third-fault-20261010a),
compressed, untracked and retained. Existing image read in place; temporary
builds removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/mapping-copy-third-fault --out results/NEW-RUN
python3 experiments/proto/archive/process-versions/mapping-copy-third-fault/extract.py \
  results/NEW-RUN experiments/proto/archive/process-versions/mapping-copy-third-fault/measurements.csv
```

Next question: if a deferred file-release callback queues a work item, does
finishing task work suffice to remove every reference to its component?
