# Atomic result candidate: withheld

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Consider recovering atomic old-value pointers only from exact native pointer slots and full-width result transport | 0; candidate withheld | Twelve CORE bodies checked in C++; IR verification passes; no KVM execution |

The scoped query decodes **71 read/write assembly sites**, with 68 attributed
accesses (39 eight-byte accesses). It finds **zero proven BTF pointer slots**
and **zero direct pointer result uses**. Scalar counters, tagged owner words
and page-table words supply no pointer identity from their width alone.
No product rule, target set or dispatch changes.

The selected bodies retain 48 unknown writers, including 19 ordinary stores;
seven store addresses lack a nonwrapping proof. This scoped result cannot
close the whole-image effect sets. Completed WK `002309` remains **2,958
own-body / 2,737 closure-complete**; APIC read/write and clock read block
**9,314 / 9,313 / 9,310** overlapping compiled roots. No new full run or
SC-owned admission loss is recorded.

[Key CSV](core-atomic-sources-20261011.csv). Raw:
`results/sc-core-atomic-sources-20261011/`, retained as
`results/sc-core-atomic-sources-20261011.tar.gz`: frozen C++ sources, commands,
query/verification output, saved WK ranks and the initial diagnostic build
failure (missing `ModuleSlotTracker.h`), corrected before the successful query.
Canonical IR/BTF and descriptor image `675d31bd1` are referenced in place.
