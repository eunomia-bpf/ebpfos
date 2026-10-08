# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings and dispatch; initializer/store/registration/copy effects; actual-object and assembly memory summaries | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Complete native callback slots cleared to zero produce NULL, retaining their writer and source object | 0 credited; next WK full run pending | Existing compiler controls and canonical LLVM verification pass; KVM pending |

Latest rule records **225 clears / 347 NULL field producers** in 184 functions;
**21 sites / 22 producers** are in 18 core functions, including scheduling,
RCU, tracing, printk and page-cache paths. **105 binding rows** gain writers.
The memory operations and ordering stay intact. Partial slots, nonzero bytes,
unknown lengths, erased roots and overruns remain unresolved; clearing one
object does not change values copied from another object of the same type.

**36 indirect calls lowered / 3,514 unresolved**, unchanged. No whole-image
binding set became closed; unclassified writes fall **37,874 → 37,649**.
WK reference: **1,759 admitted / 1,648 closure-complete** (055751).
No admission or execution increase is credited.

The [ranked queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**) and core callbacks; APIC read blocks **8,789 compiled
functions**. Counts overlap and measure priority, not admission. Their unknown
writers and update destinations remain open.

Raw: `results/sc-callback-clears-20261008.tar.gz`: `summary.json`,
`clear-sites.json`, `changed-fields.json`, `compare.py`, before/after binding
reports, `before-after-control.json`, compiler controls and verification logs.
Canonical IR/BTF/image paths are referenced; assembly plugins are the frozen
WK 055751 snapshots. Earlier evidence remains in committed report history and
`results/sc-assembly-spans-20261008.tar.gz`.
