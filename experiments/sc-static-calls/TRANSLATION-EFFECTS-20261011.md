# Translation state and callback effects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Decode control-register assignments and INVLPG as CPU state changes; retain INVPCID's 16-byte descriptor read and opaque CPU observers | Pending WK; five false callback-write effects removed in three bodies, two in CORE | Six actual bodies LLVM-verified with unchanged printed IR; existing MC/static/indirect compiler controls; no KVM |

WK's saved writer rows name `native_write_cr4` and `flush_tlb_one_user`.
The saved CORE graph reaches them from **14,354 / 14,350** image roots;
these overlapping priorities are not predicted admissions. The scoped pair
also reads `native_write_cr0`, `__mod_zone_page_state`, `mod_node_page_state`
and `ktime_get_with_offset`. Writers fall **7 → 2**; eighteen other assembly
summaries match. The two allocator writes, missing source effects and APIC
updates remain unresolved. No binding closes in this partial source scan.

The C++ rule uses MC `MOV64cr`, `INVLPG`, `INVPCID64`; it changes no source
instructions, attributes, ordering or verifier rules. Adjacent stores, changed
address registers, unsupported instructions and fault paths retain their
effects. The first INVPCID control failed because its MC name was wrong;
the failed query/control and `llvm-mc --show-inst` output are retained.

[Key CSV](translation-effects-20261011.csv). Raw:
`results/sc-translation-effects-20261011/`, compressed after publication as
`results/sc-translation-effects-20261011.tar.gz`: frozen compiler pair,
queries, paired JSON, comparison, commands and failed/passing controls.
Canonical IR/BTF remain referenced in place. WK remains the only full run;
its admission/closure delta and separate native/eBPF differential are pending.
