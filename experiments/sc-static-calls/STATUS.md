# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain native BTF fields through indexed aggregates; exclude LLVM layout guesses from producer sets | 0 credited; next WK full run pending | KVM pending |

Possible callback writes: **31,359 → 30,473** (**886 fewer**). Write summaries
change in **1,316 functions / 124 CORE members**. The rule follows the actual
native object through arrays and nested records. Stack assignment metadata
also supplies checked native storage. Unknown layouts, fragments and changed
representations stay unresolved; their writes still keep target sets open.

Static-binding target references narrow **297,170 → 237,662** across **310
bindings**. No additional set closes: **36 indirect calls lowered / 3,514
unresolved**, all **374 static bindings** still open. Both compiler suites,
canonical LLVM verification and the merged product build pass; expanded
controls fail on the baseline and pass with the rule.

The leading [ranked barriers](PRIORITY.md) retain the same owners:
`clocksource.read`, **1,491 CORE roots / 14,389 image roots**; APIC read,
**1,485 / 14,368**. Last completed WK: **2,347 admitted / 2,194
closure-complete**. No gain is attributed until WK and KVM confirm it.

Raw: `results/sc-erased-field-origins-20261008.tar.gz`: `summary.json`,
`checks.json`, `write-owner-deltas.json`, `static-binding-deltas.json`,
`unresolved-call-deltas.json`, `priority-owner-comparison.json`, before/verified
reports, `run.py`, `compare.py`, `augment.py`, source snapshots, initial
compiler failures and final controls/build logs. Diagnostic witnesses explain
the removed layout guesses. Canonical inputs stay in place. Baseline:
`results/sc-joined-field-effects-20261008.tar.gz`.
