# Source declarations on pointer merges

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain exact source containers for erased pointer merges; check every incoming native span at its source edge | Pending WK; 27 unresolved data stores recovered in two CORE scheduler bodies | Both actual bodies LLVM-verified with identical instructions; compiler boundary suites; no KVM |

Canonical and WK `145603` prepared IR give the same pair:
`__dequeue_entity` **18 → 0** unresolved stores; `dequeue_entities`
**11 → 2**, over 70 stores per input. A preceding, independently validated
native child declaration anchors the exact containing record for effects.
Every incoming pointer, callback overlay, extent and dominating declaration
remains checked. No nominal pointer type or call-field identity is recovered.
The two remaining writes select storage through CPU-offset tables.

These are two-body diagnostic counts. The later [caller-storage check](CALLER-STORAGE-EFFECTS-20261011.md)
materializes all three recorded callers of `dequeue_entities`: their incoming
storage leaves 23 stores unresolved. Exporting the helper previously omitted
21 of those checks; the generic repair preserves them. The earlier scoped
recoveries do not establish a complete image writer ledger.

The saved CORE graph puts these writers in **14,346 / 14,345** overlapping
image closures. Clock read leads the saved call ranking at **1,491 CORE /
14,389 image** roots; APIC read has **1,485 / 14,368**. Completed WK `115921`
ranks APIC read/write at **12,208 / 12,207** overlapping compiled roots and
clock at **12,203**, with no SC-owned regression. Other writers, unavailable
source effects and unknown key updates keep those sets open. No new admission
or closed image target set is claimed; WK owns the next full-run delta.

[Key CSV](source-merge-effects-20261011.csv). Frozen C++ sources, paired
outputs, commands, compiler controls and the initial failed control:
`results/sc-source-merge-effects-20261011/`, compressed after publication to
`results/sc-source-merge-effects-20261011.tar.gz`. The initial control omitted
native BTF pointer records; the corrected control checks missing/late anchors,
unknown inputs, callback overlays, erased code and overruns. Canonical assets
and WK's inputs were read in place. No image batch or execution fixture.
