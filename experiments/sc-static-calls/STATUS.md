# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Follow native BTF `percpu` pointer qualification for decoded GS memory effects | 0 credited; next WK full run pending | Both compiler suites, canonical LLVM verification and merged product build pass; KVM pending |

Unclassified writes: **34,121 → 33,354**. The rule classifies **767** more
writes as data, changing effects in **418 functions / 135 CORE members**,
including **248 additional core writes**. Qualification comes from native
fields, prototypes or closed private inputs; all pointer-merge inputs must
agree. Callback overlap, complete-span checks and unknown inputs remain.
The expanded control fails on the baseline; the final control passes.

Target sets are unchanged: **36 indirect calls lowered / 3,514 unresolved**;
no additional set closes. The [ranked queue](PRIORITY.md), refreshed against
WK 191144, still starts with `clocksource.read`: **1,491 CORE roots /
14,389 image roots**. Unattributed writers still keep that set open.
WK reference: **2,347 admitted / 2,194 closure-complete**; no gain is attributed
until its next full run and a KVM differential test.

Raw: `results/sc-percpu-field-effects-20261008.tar.gz`: `summary.json`,
`checks.json`, `data-owner-deltas.json`, `field-deltas.json`, before/final
binding reports, `priority/`, `run.py`, `compare.py`, compiler controls,
baseline failure, initial candidate and address-space correction, `source.diff`,
frozen sources, plugins and build logs. Canonical inputs are referenced
without copies. Baseline: `results/sc-machine-pointer-loads-20261008.tar.gz`.
