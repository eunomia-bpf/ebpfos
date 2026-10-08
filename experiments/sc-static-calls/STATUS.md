# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings and dispatch; initializer/store/registration/copy effects; actual-object summaries | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Bounded variable GEP accesses contribute data-only effects when their entire byte interval fits native BTF storage and avoids callback slots | 0 credited; next WK full run pending | Bounded data encoding, callback crossing, overrun, negative, unknown and erased-source compiler controls pass; KVM pending |

Latest rule classifies **10 additional stores and 27 reads** across 27 functions;
**one store and six reads** are in six core functions, including work queues and
`folio_wait_bit_common`. Memory instructions and ordering stay intact. Compiler
controls and canonical LLVM verification pass.

**36 indirect calls lowered / 3,514 unresolved**, unchanged. No whole-image
binding set became closed; unclassified writes fall **45,351 → 45,341**.
WK reference: **1,759 admitted / 1,648 closure-complete** (055751).
No admission or execution increase is credited.

The [ranked queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**) and core callbacks; APIC read blocks **8,789 compiled
functions**. Counts overlap and measure priority, not admission. Their unknown
writers and update destinations remain open.

Raw: `results/sc-bounded-effects-20261008.tar.gz`: `summary.json`,
`classified-effects.json`, `compare.py`, before/after binding reports,
`before-after-control.json`, compiler controls and verification logs.
Canonical IR/BTF/image paths are referenced; assembly plugins are the frozen
WK 055751 snapshots. Earlier evidence remains in committed report history and
`results/sc-shared-call-effects-20261008.tar.gz` (53 target memberships recovered
in 15 PMU bindings) and `sc-callback-transfers-20261008.tar.gz`.
