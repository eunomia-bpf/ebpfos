# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Prove the native write span on every input of a pointer join | 0 credited; next WK full run pending | KVM pending |

Possible callback writes: **31,781 → 31,359**, a net reduction of **422**.
Write summaries change in **217 functions / 27 CORE members**. Each incoming
address needs its own complete native span. Callback overlap, unknown inputs,
other address spaces and address-changing cycles remain unresolved. LLVM
record layout alone cannot exclude their writes.

Both compiler suites, canonical LLVM verification and the merged product
build pass. Expanded controls fail on the baseline and pass with the rule.
Target sets remain **36 indirect calls lowered / 3,514 unresolved**; no
additional set closes. Binding and unresolved-call reports are unchanged,
so the [ranked queue](PRIORITY.md) remains valid: `clocksource.read` blocks
**1,491 CORE roots / 14,389 image roots**.

Last completed WK: **2,347 admitted / 2,194 closure-complete**. No gain is
attributed until the next full run and KVM differential test.

Raw: `results/sc-joined-field-effects-20261008.tar.gz`: `summary.json`,
`checks.json`, `data-owner-deltas.json`, before/after binding reports,
`run.py`, `compare.py`, baseline/final compiler controls, control correction,
`source.diff`, frozen sources and build logs. Canonical inputs stay in place.
Baseline: `results/sc-machine-flag-effects-20261008.tar.gz`.
