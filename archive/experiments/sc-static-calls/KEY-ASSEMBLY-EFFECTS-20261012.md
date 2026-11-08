# Private static-call key slots and assembly writes

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain symbolic assembly writers of private key-pointer slots alongside their ordinary producers | None claimed; WK acceptance pending | Old compiler misses the module writer; repaired module/inline publication controls and compiler suites pass; KVM differential pending |

The old control closes two known keys while assembly selects a third through
the same private slot. Discovery now retains an unindexed assembly obligation,
even without a source ELF, and refuses publication without dropping known keys.
The ordinary private-slot and registration controls still pass.

Paired checks on eleven canonical APIC source functions produce identical
read/write rows: both bindings remain open. This repairs source-effect safety;
it closes neither the unknown update destinations nor the image's write ledger.
LLVM/Clang 18.1.3; canonical IR/BTF read in place. No image batch or guest run.

[Key CSV](key-assembly-effects-20261012.csv). Frozen sources, malformed first
input, premature test launch, reproduced omission and successful checks:
`results/sc-key-assembly-20261012.tar.gz`.
