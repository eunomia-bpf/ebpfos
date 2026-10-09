# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exclude a record allocation's data writes only when every matching native definition excludes code at that span | 0 credited; next WK full run pending | KVM pending |

Whole-image unknown writes: **22,771 → 22,319** (**452 fewer**, 150 functions).
CORE accounts for **48 effects in seven functions**, including
**28 in `handle_mm_fault`**. Complete source declarations and physical storage
must agree; callback/erased-code spans, partial declarations, changed layouts,
multiple objects and out-of-bounds spans remain unknown. Ambiguous record
identities stay ambiguous for field and target discovery.

No target set closes: **36 indirect calls lowered / 3,514 unresolved**;
all **374 static bindings** remain open. Field/call/static report projections
are unchanged, so the [ranked CORE queue](PRIORITY.md) is unchanged.
Latest completed WK: **2,382 admitted / 2,228 closure-complete**; no gain attributed.

Both compiler suites, native-type controls, canonical LLVM verification and
merged compiler build pass. Extended controls fail on the baseline.
These are compiler checks; no execution claimed.

Raw: `results/sc-native-source-contracts-20261009.tar.gz`: `summary.json`,
`checks.json`, `compare.py`, before/guarded reports, removed/added effects,
CORE membership, frozen sources, controls, build/suite/pipeline logs and
source-contract diagnostics. Initial compiler/diagnostic defects are retained.
Baseline: `results/sc-source-domains-20261009.tar.gz` (guarded reports).
Canonical inputs stay in place; expanded outputs removed.
