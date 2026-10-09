# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Match native bitfields to complete integer storage; retain callback/data fields | 0 credited; next WK full run pending | KVM pending |

Possible callback writes: **30,405 → 29,832** (**573 fewer**).
Write summaries change in **123 functions / 9 CORE members**, with **36**
additional classified CORE writes in allocation, printk and trace-call paths.
Complete callback clears: **154 → 167**. Shared bit storage must fit every
native bit interval; overlapping bits/code and changed physical layouts stay
unresolved. Five callback fields gain source effects; instructions stay unchanged.

Both call suites, BTF type-pass controls, canonical LLVM verification and
merged compiler builds pass. Expanded controls fail on the baseline and pass with the rule.
No additional call set closes: **36 indirect calls lowered / 3,514
unresolved**, all **374 static bindings** still open. Four unresolved-site
summaries change; static bindings are unchanged. Re-ranking passes **77,310**
M2 membership checks; the top 20 of the [ranked queue](PRIORITY.md) are unchanged:
`clocksource.read` blocks **1,491 CORE roots / 14,389 image roots**.

Last completed WK: **2,347 admitted / 2,194 closure-complete**. No gain is
attributed until WK and KVM confirm it.

Raw: `results/sc-bitfield-storage-20261009.tar.gz`: `summary.json`,
`checks.json`, `write-owner-deltas.json`, `field-deltas.json`, before/verified
reports, `priority/`, `run.py`, `compare.py`, `augment.py`, baseline/final compiler
controls, `source.diff`, frozen sources and build logs. Canonical inputs stay in place.
Baseline: `results/sc-current-cpu-sources-20261008.tar.gz`.
