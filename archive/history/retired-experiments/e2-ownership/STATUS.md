# E2 status — synchronization inference paused for BusyBox closure

- Works: LLVM new-PM ownership pass inside normal Kbuild; 12 sampled object variants, 571 exact crossing rows, 36 proposed family instances. `contract.yaml` remains `e2-draft-1` for workstream Z.
- Phase 2/3 raw: `results/e2-ir-20261001/`, `results/e2-scale-20261001/`, `results/e2-kvm-20261001T083144Z/`. The last is a real 4-vCPU/2 GiB KVM run with measured exact-access executions, not actual `D_L`.
- Phase 4 static: `results/e2-sync-20261001/static-ir/`; 571/571 crossing rows matched, 92 have nonempty must-held sets, 48 classifiable sides. AA must-alias pairing remains conservative.
- Phase 4 focused raw: `results/e2-sync-20261001/address-ir/` and `results/e2-sync-kvm-20261001T085900Z/`; pinned `b19450ad...`, Clang/LLVM 18.1.3, `CONFIG_LOCKDEP/PROVE_LOCKING/LOCK_STAT=y`, four-vCPU/2 GiB KVM; 44,847/44,847 trace entries, 6,977 instrumented accesses. Pipe/eventfd private access and lock-instance tables: `sync/owned-sites.tsv`, `sync/owned-state.tsv`.
- Finding: 1,043/1,535 pipe_inode_info accesses held an embedded pipe mutex; separately allocated pipe_buffer parent relation is unproved. 395/456 eventfd private accesses held its embedded wqh lock; 51 poll count reads occurred under epoll's lock after wait registration. No focused crossing has a complete synchronization **and lifetime** proof.
- Candidate cutover/quiesce set and clean replacement family obligations: `sync-cutover.yaml`; waiters/callbacks, external refs, and poll ordering are unresolved. This proposal does not authorize automatic cutover.
- Previous phase-2 blocker sequence: image link undefined IRQ symbol; no serial console; no trace site format; third guest produced measured counts. Kept for maintainer review.
- Next E2 step after closure work: enumerate cross-object wait/RCU lifetime holders and validate cutover drain/rebind. E2 inference paused by maintainer; active task is clean tmpfs regular file component.
