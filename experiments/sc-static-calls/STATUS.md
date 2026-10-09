# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Unknown writes retain every matching native callback field | 0 credited; next full WK pending | KVM pending |
| All matching native SSA declarations constrain memory effects | 0 credited; next full WK pending | KVM pending |
| Native SysV varargs descriptor effects | 0 credited; next full WK pending | KVM pending |
| Complete PKRU register instruction effects | 0 credited; next full WK pending | KVM pending |

Unassigned effects: **22,724 → 22,705**: **36 scoped/resolved**, including
**12 CORE sites in two functions**; **17 additional effects retained**, none
in CORE. Unknown values reach every matching native callback field; copies
and full zero clears retain their source/NULL producers. Original per-CPU
views, private inputs, intermediate merges, bounds and declaration dominance
remain required. Both compiler suites, canonical LLVM verification and the
merged build pass; the same new control fails against the previous analysis.

All **1,608 field sets / 374 static bindings** remain open; **3,514 IR call
sites** remain unlowered. Nominal function targets, existing prototypes and
dispatches are unchanged; producer dependencies broaden 99 object summaries.
APIC read and `clocksource.read` remain the first hubs in [the ranking](PRIORITY.md).
WK 121314 predates this rule: **2,717 admitted / 2,520 closure-complete**;
no execution or admission increase attributed to SC.

Raw: `results/sc-ambiguous-write-domains-20261009.tar.gz`: `summary.json`,
`checks.json`, effect deltas, before/guarded reports, compiler snapshots,
controls, `source.diff` and `priority/`. Previous steps:
`results/sc-ambiguous-storage-effects-20261009.tar.gz`,
`results/sc-varargs-effects-20261009.tar.gz`. Indexing stays deferred
(`results/sc-indexed-field-effects-20261009.tar.gz:decision.json`).
Canonical IR/BTF/images stay in place; raw outputs are compressed.
