# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain native fields and complete spans through exact current-CPU rebasing | 0 credited; next WK full run pending | KVM pending |

Possible callback writes: **30,473 → 30,405** (**68 fewer**). Write summaries
change in **38 functions / 9 CORE members**, including printk and RCU paths.
The existing LLVM MC decoder identifies the CPU-offset load; the actual
per-CPU template supplies its BTF fields. Interior offsets remain explicit.
Code slots, integer-erased callbacks, unknown selectors and changed layouts
retain their unresolved effects. Source instructions remain unchanged.

Both compiler suites, canonical LLVM verification and the merged product
build pass. Expanded controls fail on the baseline and pass with the rule.
No additional call set closes: **36 indirect calls lowered / 3,514
unresolved**, all **374 static bindings** still open. Binding and unresolved
call reports are unchanged; the [ranked queue](PRIORITY.md) stays valid:
`clocksource.read` blocks **1,491 CORE roots / 14,389 image roots**.

Last completed WK: **2,347 admitted / 2,194 closure-complete**. No gain is
attributed until WK and KVM confirm it.

Raw: `results/sc-current-cpu-sources-20261008.tar.gz`: `summary.json`,
`checks.json`, `write-owner-deltas.json`, `field-deltas.json`, before/verified
reports, `run.py`, `compare.py`, `augment.py`, baseline/final compiler controls,
`source.diff`, frozen sources and build logs. Canonical inputs stay in place.
Baseline: `results/sc-erased-field-origins-20261008.tar.gz`.
