# One-hop native import pointer layout audit (2026-10-02)

From the same Kbuild object DWARF, the planner compared one hop of named
`struct`/`union` pointer members in the five matching direct aggregate
pointees (`bio`, `page`, and `net_device`). Across those five consumer/provider
pairs, 93 target occurrences were found: 48 printed layouts match, 39 have
no layout in either object, and 6 lack the consumer layout. There were no
observed layout mismatches. Each import now carries these status counts in
`contract.yaml`; the per-target results and `pahole` dumps are under
`results/p-nested-layout-20261002/raw/import-types/layouts/`.

A same-build fixture with identical outer layouts and different nested
`struct inner` fields produced `layout_mismatch`. This check covers named
pointer members one hop deep; typedef pointers, deeper targets, provenance,
lifetime, and callable admission remain unresolved. The four cuts and
337-candidate coverage screen are unchanged. This was a static audit; no
guest execution or verifier admission is claimed.
