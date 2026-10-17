# XArray next-present search preserves partial iterator writes

**Question.** Can the unchanged loop split admit canonical `xas_find`, retaining
its initial load, empty-slot scan, node adjustment and every iterator write?
Completed WK `084455Z` records its loop rejection on **838 overlapping BusyBox
paths**. Existing marked/conflict iterator measurements do not answer this
next-present search.

**Setup.** Extract only this canonical closure with its real `xas_load` and
`xas_start` bodies. C++ inlines both for observation/BPF, then applies the
existing [generic split](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate four-vCPU, 1-GiB KVM guests test 486 point-lookup states: direct roots,
one-/two-/three-level trees, restart/current/bounds/error states, slot-edge
starts, empty subtrees, maximum-index exits and full-width maxima. Ordinary
pointers, a value entry and retry entry have distinct returned representations.
The original and observed native bodies match an independent search model and
complete final image. Compiled execution checks every ordered native prefix
and the partial source image at every entry return.

**Result.** Uncut rejects its loop at instruction 358 after 220 processed
instructions. Both primitives and the sixteen-call group verify independently
with the 1,000,000-instruction limit unchanged:

| Calls per entry | Processed instructions | Record bytes | Comparisons | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 997 | 544 | 486 | 24,156 |
| 16 | 1,060 | 544 | 486 | 1,420 |

All **972 separate-native/JIT comparisons** preserve **207,468 ordered
accesses**, including **100,380 writes**, exact results and complete final
images, zero errors. All 486 original calls match the model. All 25,576
pending returns retain the exact partial write image and result sentinel;
complete/invalid re-entry changes nothing. Every cut executes and resumes:
one-step phase totals are 192 initial-load, 23,407 empty-slot and 557
node-adjustment returns. No independent native-edge count is claimed.

## Exact compiler shape for U

Label source blocks before real-helper inlining. Taken backedges retain all
source effects and PHI predecessor stores, set phase and return pending;
resumption dispatches to that header. Forward exits stay ordinary exits.

| Phase | Exact cut | Saved state and prior effects | Resumption |
|---:|---|---|---|
| 1 | `xas_load.bb.3.i → xas_load.bb.1.i` | Loaded child entry, iterator/field addresses and exit values. Prior node/slot writes and the following node-shift read have executed. | Test the saved child and continue the original initial descent; do not replay the parent load or writes. |
| 2 | `xas_find.bb.19 → xas_find.bb.12` | Current node, incremented byte offset, advanced index, maximum and exit values. Slot/index stores, the node-shift read and maximum test have executed. | Enter the outer scan with the saved node/index/slot; do not repeat the advancement or shift read. |
| 3 | `xas_find.bb.15 → xas_find.bb.13` | Adjusted node and slot, cached outer index, field addresses and exit values. Parent climbing or child descent has already written `xa_node`/`xa_offset`. | Test saved slot for 64, then climb or read the next slot; do not redo the preceding node adjustment. |

A NULL parent follows the source's forward exit and writes `XAS_BOUNDS` (1).
An index beyond `max` follows its original exit. The tested canonical IR has
no sibling-skipping branch, unlike the current source text; no result is
claimed for that unrepresented branch. Cursor fields may be between source
updates while pending; no extra stable-iterator invariant is imposed.

The unchanged record has 68 full-width cells: 0 iterator argument, 1 maximum,
2–3 unused, 4 phase, 5 result, 6–43 thirty-eight cross-block source values,
44–60 seventeen original PHIs, and 61–67 seven generated PHI reloads.
[saved-values.csv](saved-values.csv) maps every saved cell to its original
SSA definition and PHI incoming values; [source-values.csv](source-values.csv)
retains those definitions. This includes captured arguments, node/index/slot
values, encoded child and parent pointers, field addresses and exit joins.
Completion writes cell 5, sets phase 4 and returns 1; pending returns 0;
complete returns 1 unchanged; invalid/NULL record returns 2. Sixteen finite
ordinary calls share an entry. No state encoding or source bound is refined.

**What it teaches.** An iterator split must preserve the partial write image,
not just the eventual entry. Source advancement can update index before a
later node adjustment. Resuming an earlier block would repeat writes or move
reads. The caller's lookup granularity also matters: the first fixture copied
a conflict iterator's nonzero `xa_shift`, causing 128 point-model mismatches.
The original and observation clone agreed in all 486 initial cases; compiled
execution was unlaunched. Setting the new point fixture's initial shift to
zero repairs the model contract. Both fresh guests then pass. All executable
source sections remain identical across attempts; the failed run is retained.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[writes](writes.csv), [boundaries](boundaries.csv), [native](native.csv),
[initial native](initial-native.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-xas-find-20261013-preflight/`, `-01/`, `-02/`.

LLVM 18.1.3/BPF v3; actual image Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
It differs from WK's current L1 image; stock verifier/JIT semantics and limits
are unchanged. Private checked reads/writes leave live XArray typing, authority,
lifetime, locking and compiled re-entry open. No product rule, new KOperation,
native registration, full run or WK admission gain.

```sh
python3 experiments/proto/archive/loops/xas-find-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/xas-find-verified-steps/extract.py --raw results/<fresh-run> \
  --failed results/proto-xas-find-20261013-01
```

Use `--source <retained-source.bc.gz>` after preflight retirement. Python
orchestrates/reports; LLVM transforms and libbpf control are C++.
