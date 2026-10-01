# E2 status

- Works: new-PM LLVM pass in normal Kbuild of seven objects from pinned gitlink `8c22fefe...` archive, real `CONFIG_TMPFS=y`; IR fixture passes.
- Static raw: `results/e2-ir-20261001/final-ir/`, `final-kbuild.log`; Clang/LLVM 18.1.3. Boundary view has 322 distinct exact IR operations collapsed into seven proposed transaction families.
- Dynamic raw: `results/e2-kvm-20261001T081017Z/`; real 4-vCPU, 2 GiB KVM, six 4096-byte syscall checks pass, trace 300/300 entries. Counts: pipe write/read 2/1, tmpfs write/read 11/6, splice file→pipe/pipe→file 24/33.
- Limits: 2,655 AA may-alias and 16,764 helper may-modref records are candidates; only 33/330 boundary-view exact records have candidate lock scopes; interprocedural ownership/RCU remain unresolved. Counts are a precursor to `D_L`, not actual retired-provider calls.
- Blocker sequence: image link `asm_ebpfos_runtime_irq_vector` undefined; first KVM no serial console; second KVM no trace site records (format section absent); third KVM produced measured counts. Reported for coordinator review; stop further guest workaround line.
- Phase 3 static: pinned gitlink `b19450ad...`, 13 selected Kbuild objects, `CONFIG_TMPFS=y`, `CONFIG_UNIX=y`; 12 object variants, 571 crossing rows (526 unique sites), 36 per-object family instances; 89/571 candidate scoped. Raw: `results/e2-scale-20261001/ir/`, `kbuild-2.log`; per-object TSVs in `scale/`.
- Phase 3 dynamic: real 4-vCPU/2 GiB KVM run, 14 syscall checks plus BusyBox pipe, trace 419/419; raw `results/e2-kvm-20261001T083144Z/`, image build in `results/e2-scale-20261001/`. Measured eventfd 5/5, timerfd 2/2, epoll 13/4, Unix 9/6 crossing executions per paired syscall paths; 137/137 site pairs matched exact IR. These are precursors to `D_L`, not retired-provider calls.
- Outcome: discovery and grouping scale to this sample; semantic ownership, indirect dispatch, lifetime and synchronization remain unresolved for automatic componentization.
