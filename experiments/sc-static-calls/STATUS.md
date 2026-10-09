# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve incoming native storage spans and callback overlays through pointer merges | 0 credited; next WK full run pending | KVM pending |

Equal native child types no longer hide their incoming parents' callback
storage or extents. Constant and bounded spans check every incoming view,
including nested declarations. Unknown values remain unknown on all affected
fields; erased storage, unknown inputs and advancing cycles remain unresolved.

Compared with 93fd9873: **110 global effects removed, 1,598 restored**
(**12 removed / 171 restored in CORE**). Five newly scoped writes retain
unknown callback values. Globally unattributed writes: **22,015 → 23,503**.
No target set closes: **1,600 fields** open, **36 indirect calls lowered /
3,514 unresolved**, **374 static bindings** open. Call-owner/field/target
projections and static reports match the baseline. [Priority queue](PRIORITY.md).
Latest completed WK: **2,495 admitted / 2,338 closure-complete**; no gain attributed.

Both compiler suites, extended native-type controls, canonical LLVM verification
and merged compiler build pass. The baseline fails the new overlay control.
No execution claimed.

Raw: `results/sc-merged-storage-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, comparison scripts/effect deltas, before/guarded reports,
`priority/`, frozen sources, compiler/control/suite logs and `source.diff`.
Initial failed controls and earlier diagnostic stages retained. Baseline:
`results/sc-enclosing-source-effects-20261009.tar.gz` (guarded reports).
Canonical inputs stay in place; expanded outputs removed.
