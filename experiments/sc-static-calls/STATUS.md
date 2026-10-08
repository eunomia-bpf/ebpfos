# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings/dispatch and source storage effects | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Retain integer/scalar code-storage effects from actual function addresses and callee uses | 0 credited; next WK full run pending | Canonical LLVM verification and both compiler suites pass; KVM pending |

The expanded storage control fails on baseline `ab035cdf` and passes on the
candidate. Function-address writes into integer fields/scalar objects stay
visible; no prototype is invented. Already typed code slots retain their
existing protection. Unclassified writes: **40,674 → 40,948**. Every field
and static target set is unchanged; no additional set closes:
**36 indirect calls lowered / 3,514 unresolved**.

The [ranked queue](PRIORITY.md) remains unchanged: clocksource reads block
**1,483 CORE roots / 14,387 image roots**, followed by fwnode and PMU calls.
WK 152148 reference: **2,016 admitted / 1,857 closure-complete**; no gain is attributed
to this correction.

Raw: `results/sc-integer-code-effects-20261008.tar.gz`: `summary.json`,
`checks.json`, before/precise binding reports, `probe.log`, compiler controls,
baseline control failure, `source.diff`, frozen sources and compiler identities.
The intermediate missed integer callee-use control and broader object
protection are retained. Canonical inputs are referenced without copies.
