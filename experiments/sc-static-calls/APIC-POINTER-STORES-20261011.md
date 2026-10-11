# APIC selected-driver stores

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Additional global pointer-slot rule withheld: existing typed source effects already follow the driver assignment | 0; compiler unchanged | Eleven actual bodies pass LLVM verification; no KVM |

All 31 reads of `apic` retain `apic_physflat` and `apic_noop`, as does the
assignment in `apic_install_driver`. Mutable storage, public parameter inputs
and incomplete registration storage remain unknown. Missing driver producers
do not explain the current APIC binding barrier. No extra rule or proposed
compiler control is retained.

[Key CSV](apic-pointer-stores-20261011.csv). LLVM 18.1.3 query, frozen compiler
inputs and unused control proposal: `results/sc-apic-object-slots-20261011.tar.gz`.
Canonical IR/BTF/ELF are read in place; no full-image batch is launched.
