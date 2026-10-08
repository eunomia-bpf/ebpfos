# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed bindings/dispatch and source initializer, store, registration, copy, clear, assembly, register and stack effects | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Private address parameters inherit every retained actual object's type and byte-span proof | 0 credited; next WK full run pending | Complete canonical LLVM pipeline and compiler controls pass; KVM pending |

Latest rule classifies another **153 stores / 171 reads / 7 memory intrinsics**
as data effects; core **24 stores / 17 reads**, including printk and RCU.
An erased private parameter recovers a nominal type only when all inputs agree.
Public, address-taken, missing, mixed and unproved recursive inputs remain open;
callback slots still require their ordinary source and prototype analysis.

Unclassified writes fall **35,176 → 35,016**. Three field reader rows narrow;
function target sets and static binding rows are unchanged. **36 indirect calls
lowered / 3,514 unresolved**; no additional binding set closes.
WK reference: **2,009 admitted / 1,845 closure-complete** (canonical 093152).
This rule is not credited with that run's gains; newer full batches are running.

The [ranked queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**) and core callbacks. WK 093152 reports APIC read blocking
**8,801 compiled functions**. Counts overlap and measure priority, not admission;
unknown writers and update destinations remain open.

Raw: `results/sc-private-addresses-20261008.tar.gz`: `summary.json`,
`classified-effects.json`, `changed-fields.json`, `compare.py`, before/after
binding reports, compiler controls, verification logs, frozen sources and
`source.diff`. Logs retain repaired test-harness path/fixture failures and a
control setup that omitted its native object description. Baseline outputs are
cached from `results/sc-stack-storage-20261008.tar.gz`; shared compiler headers
and assembly plugins are frozen identically. CORE membership uses M2's current
070628 archive. Canonical IR/BTF/image paths are referenced, never copied.
