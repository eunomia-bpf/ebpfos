# E2 status

- Works: new-PM LLVM pass in normal Kbuild of seven objects from pinned gitlink `8c22fefe...` archive, real `CONFIG_TMPFS=y`; IR fixture passes.
- Static raw: `results/e2-ir-20261001/final-ir/`, `final-kbuild.log`; Clang/LLVM 18.1.3. Boundary view has 322 distinct exact IR operations collapsed into seven proposed transaction families.
- Dynamic raw: `results/e2-kvm-20261001T081017Z/`; real 4-vCPU, 2 GiB KVM, six 4096-byte syscall checks pass, trace 300/300 entries. Counts: pipe write/read 2/1, tmpfs write/read 11/6, splice file→pipe/pipe→file 24/33.
- Limits: 2,655 AA may-alias and 16,764 helper may-modref records are candidates; only 33/330 boundary-view exact records have candidate lock scopes; interprocedural ownership/RCU remain unresolved. Counts are a precursor to `D_L`, not actual retired-provider calls.
- Blocker sequence: image link `asm_ebpfos_runtime_irq_vector` undefined; first KVM no serial console; second KVM no trace site records (format section absent); third KVM produced measured counts. Reported for coordinator review; stop further guest workaround line.
- Next: coordinator can use the typed contract skeleton and site counts to prioritize lock/RCU and escape analysis before automatic rewriting.
