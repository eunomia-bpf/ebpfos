# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings and dispatch; initializer/store/registration/copy effects; actual-object summaries | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Decode bound assembly memory operands; exclude complete native data spans, including per-CPU templates, from callback effects | 0 credited; next WK full run pending | Existing compiler controls and canonical LLVM verification pass; KVM pending |

Latest rule identifies **4,224 assembly writes and 6,530 reads** as data-only;
**1,474 writes and 2,303 reads** are in 845 core functions, including mutex,
scheduling, tracing and allocation paths. Complete native scalar globals also
resolve **1,517 IR stores, 6,897 reads and 90 memory intrinsics** (core: 23 stores,
583 reads). Assembly, memory instructions and ordering stay intact. Unknown
addresses, changed registers, callback crossings and overruns stay unresolved.

**36 indirect calls lowered / 3,514 unresolved**, unchanged. No whole-image
binding set became closed; unclassified writes fall **45,341 → 37,874**.
WK reference: **1,759 admitted / 1,648 closure-complete** (055751).
No admission or execution increase is credited.

The [ranked queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**) and core callbacks; APIC read blocks **8,789 compiled
functions**. Counts overlap and measure priority, not admission. Their unknown
writers and update destinations remain open.

Raw: `results/sc-assembly-spans-20261008.tar.gz`: `summary.json`,
`assembly-data-effects.json`, `classified-effects.json`, `compare.py`, before/after
binding reports, `before-after-control.json`, compiler controls and verification
logs (including corrected control failures).
Canonical IR/BTF/image paths are referenced; assembly plugins are the frozen
WK 055751 snapshots. Earlier evidence remains in committed report history and
`results/sc-bounded-effects-20261008.tar.gz`.
