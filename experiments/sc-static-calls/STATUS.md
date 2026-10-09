# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Scope decoded assembly writes to every overlapping native callback field | 0 credited; next WK full run pending | KVM pending |

**Eight assembly writes in five functions** now retain unknown values on
`callback_head.func`, including **four effects in two CORE functions**.
Every write span must fit its native storage, including union alternatives.
Unknown addresses, modified bases, erased storage, unbounded spans and mixed
write overruns retain global effects. Read effects and instructions are preserved.

Globally unattributed writes: **23,503 → 23,495**; scoped unknown writes:
**309 → 317**. No target set closes: **1,600 fields** open, **36 indirect calls
lowered / 3,514 unresolved**, **374 static bindings** open. Call-owner/field/target
projections, static reports and assembly effect counters match the baseline.
[Priority queue](PRIORITY.md): clocksource.read still blocks **1,491 CORE /
14,389 image roots**. Latest completed WK: **2,495 admitted / 2,338
closure-complete**; no gain attributed.

Both compiler suites, extended native-type controls, canonical LLVM verification
and merged compiler build pass. The baseline fails the new assembly scope
control. No execution claimed.

Raw: `results/sc-assembly-write-domains-20261009.tar.gz`: `summary.json`,
`checks.json`, comparison scripts/effect deltas, before/guarded reports,
`priority/`, frozen sources, compiler/control/suite logs and `source.diff`.
Initial control lacked the x86 target triple; corrected setup and failed log
retained. Baseline: `results/sc-merged-storage-effects-20261009.tar.gz`
(guarded reports). Canonical inputs stay in place; expanded outputs removed.
