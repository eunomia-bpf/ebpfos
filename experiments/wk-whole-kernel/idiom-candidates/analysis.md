# Canonical source idiom annotations

Four CSV parts retain diagnostic idiom sets for 20,985 named source functions;
each part is below 1 MB. Reporting reads these durable tables rather than an
aged raw archive. Empty sets are observed empty sets; names outside the tables
are explicitly annotation-unavailable. Primary cause, compilation, named-body
admission and closure do not depend on these annotations.

The read-only LLVM census was rebuilt on 2026-10-13 from
`tools/componentizer/idioms/census.cpp` against the unchanged canonical IR
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`,
canonical ELF and native-symbol table. These are current diagnostic candidates,
not an assertion that every annotation equals the retired October 6 census.
No function compilation or KVM load was repeated for this extraction.

Raw command log, selection, compressed census and recovery counters:
`results/wk-20261012T212637Z/report-recovery/`. The completed run's
[analysis and key CSV](../../../archive/history/wk-runs/wk-20261012T212637Z.md)
record the independent compiler and KVM work. The annotations are retained here
on the PVC and committed before the raw recovery payload retires.
