# Remaining CORE store domains

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Validate explicit enclosing views against retained child declarations | 0; candidate withheld, all 47 unmatched stores unchanged | Five actual bodies LLVM-verified; no KVM |
| Recover source-private caller inputs after promotion to hidden globals | 0; candidate withheld, all 47 unmatched stores unchanged | Same five-body check; no KVM |

Saved [CORE/image ranks](PRIORITY.md) still put clock/APIC first; WK names no
SC-owned regression. The largest CORE unmapped-store writers include
`dequeue_entities` and `__dequeue_entity`. Their decoded parent pointers and
CPU-offset-table selections still lack complete enclosing storage domains.
An additional source view or the surviving `DISPFlagLocalToUnit` flag does
not supply that proof. No product rule, target-set closure or admission gain.

[Key CSV](core-source-spans-20261011.csv). Raw
`results/sc-core-source-spans-20261011/`, compressed after publication to
`results/sc-core-source-spans-20261011.tar.gz`, retains frozen source, both
withheld candidates, query, all three outputs, build logs, commands and hashes.
The five-body extract retains declarations outside its scope; its store
counts are not WK's linked-image counts. Canonical assets stayed in place.
