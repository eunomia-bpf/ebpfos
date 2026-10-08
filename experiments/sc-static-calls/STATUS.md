# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed static bindings; source initializer/store/registration effects; closed-call dispatch; source views and memory-effect analysis | 0 credited; WK acceptance pending | Compiler controls pass; KVM pending |
| Complete callback slots copied by `memcpy` / `memmove` contribute source field effects; both ends use the same representation | 0 credited; next WK full run pending | Copy, nested-array, prototype, partial-span and pointer-observer compiler controls pass; KVM pending |

Latest rule resolves **32 whole-image memory transfers** and adds producers or
readers to **135 binding entries**, including `clocksource.read` assignments in
`register_refined_jiffies` and `setup_arch`. Copy bytes and ordering stay intact.
Unknown sources, incomplete slots and incompatible BTF prototypes remain open.
Compiler controls and canonical LLVM verification pass.

**36 lowered / 3,514 unresolved**; known target sets are unchanged.
**45,351** unclassified memory effects still leave core sets open. WK reference:
**1,759 admitted / 1,648 closure-complete** (055751); no admission increase or
execution is credited to this rule.

The [ranked core queue](PRIORITY.md) remains clocksource reads (**1,481 core /
14,371 image roots**), followed by core callback fields. APIC read blocks
**8,789 compiled functions**. Counts overlap and measure priority, not admission.

Raw: `results/sc-callback-transfers-20261008.tar.gz`: `summary.json`,
`compare.py`, `copy-producers.json`, binding reports, compiler controls and
whole-image verification logs. Baseline SC is rebuilt with the same shared
headers; comparisons use BTF record/member IDs. Assembly compilers are the
frozen WK 055751 snapshots; canonical IR/BTF/image paths are referenced.
Native Linux / eBPF KVM differential and next WK acceptance remain pending.
Earlier evidence remains in the committed report history and compressed
`results/sc-register-effects-20261008.tar.gz`, `sc-data-spans-20261008.tar.gz`,
`sc-pass-order-20261008.tar.gz`, `sc-mc-memory-20261008.tar.gz`,
`sc-write-spans-20261008.tar.gz` and `sc-source-inputs-20261008.tar.gz`.
