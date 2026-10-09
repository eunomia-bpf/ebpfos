# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| All matching native SSA declarations constrain memory effects | 0 credited; next full WK pending | KVM pending |
| Native SysV varargs descriptor effects | 0 credited; next full WK pending | KVM pending |
| Complete PKRU register instruction effects | 0 credited; next full WK pending | KVM pending |

Unassigned effects: **23,553 → 22,724**: **902 resolved**, including
**109 CORE sites in 29 functions**; **73 additional code-storage effects
retained**, none in CORE. Both compiler suites, canonical LLVM verification
and the merged build pass. The same new control fails against the previous
analysis. Overlays, erased code, bounds and declaration dominance remain
required; ambiguous declarations supply no call-field identity.

All **1,604 field sets / 374 static bindings** remain open; **3,514 IR call
sites** remain unlowered. Known targets, prototypes, producers and dispatches
are unchanged. APIC read and `clocksource.read` remain the first hubs in
[the ranking](PRIORITY.md). No execution or admission increase claimed.

Raw: `results/sc-ambiguous-storage-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, effect deltas, before/guarded reports, compiler snapshots,
controls and `source.diff`. Previous steps: `results/sc-varargs-effects-20261009.tar.gz`
and `results/sc-register-state-effects-20261009.tar.gz`. Indexing stays deferred
(`results/sc-indexed-field-effects-20261009.tar.gz:decision.json`).
Canonical IR/BTF/images stay in place; raw outputs are compressed.
