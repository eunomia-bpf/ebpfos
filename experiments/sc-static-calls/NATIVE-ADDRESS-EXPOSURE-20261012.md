# Native address exposure

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Check the missing native-address premise before restoring slot closure | 0 measured; no compiler rule changed | Eight scoped lookup decodes match ELF and System.map; host diagnostic only |

With canonical `KALLSYMS_ALL`, generated tables expose both delay slots,
both APIC keys and four currently encoded constant callback arrays without
LLVM global uses. Private linkage and an MC symbol-reference scan alone
cannot establish native nonescape. This does not demonstrate a writer reaching
any slot, an unsafe executed closure, or admission recovery.

The four delay losses remain open. Required source facts include saved-frame
argument transport and generated-address flows into actual readers/writers;
P’s frame fact alone would not complete that proof. APIC key updates and
unattributed writers remain unresolved. [Largest blockers](PRIORITY.md).
No fixture, whole-image round, KVM or canonical asset copy. The first diagnostic
rejected unrelated duplicate local ELF symbols; selected-name indexing repairs it.

[Key CSV](native-address-exposure-20261012.csv). Raw decoder, failed/corrected
commands and selected source rows: `results/sc-native-addresses-20261012T103432Z/`,
retained compressed as `results/sc-native-addresses-20261012T103432Z.tar.gz`.
