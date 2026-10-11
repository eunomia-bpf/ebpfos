# Native pointees through selected fields

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain the common native pointee of every field in a finite SSA offset selection | Pending WK; one unresolved CORE allocator store recovered | Actual bodies LLVM-verified with unchanged instructions; existing compiler suites; no KVM differential |

`reclaim_list_global` selects tree fields at offsets 8 or 16. Both point to
the same native record. The C++ type walk now retains that common pointee
through the seeded backedge, without selecting one field or its producers.
Every offset must name a complete native pointer field; mixed pointees,
scalar/unaligned/outside fields, unknown indices and seedless cycles refuse.

Canonical and WK `145603` prepared checks agree: this body's unresolved
stores **12 → 11**; `flush_tlb_mm_range` stays **2 → 2**, and
`perf_get_regs_user` **0 → 0**. Exactly one of 72 verdicts changes per input;
all original instructions remain identical. Other unknown source writes,
unavailable effects and unresolved updates keep APIC/clock target sets open.

The saved CORE graph reaches this writer from **14,345** image roots.
Clock read leads at **1,491 CORE / 14,389 image** roots; APIC read has
**1,485 / 14,368**. Completed WK `115921` ranks APIC read/write at
**12,208 / 12,207** overlapping compiled roots and reports no SC-owned loss.
These populations differ; none of these reach counts is an admission gain.

[Key CSV](finite-field-pointees-20261011.csv). Frozen C++ sources, paired
queries and compiler controls: `results/sc-core-native-flows-20261011/`,
compressed after publication to `results/sc-core-native-flows-20261011.tar.gz`.
LLVM/Clang 18.1.3; canonical IR/BTF and WK inputs read in place. No image run
or execution fixture; WK owns the next full-run acceptance measurement.
