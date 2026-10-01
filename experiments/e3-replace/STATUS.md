# E3 status (2026-10-01)

- Generic BTF-generated `file_operations` route, canonical component frame,
  and per-file Linux entry counter are in the pinned kernel. Real 4-vCPU KVM
  routed-Linux BusyBox fixture: 30,000 ordered records, CRC32 `f8225997`,
  stable PID/FD/OFD/inode, 30,000 Linux entries per endpoint:
  `results/e3-20261001T084930Z/`. No live component cutover yet.
- Read-only BTF pipe ring metadata and ordered `tee` byte export passed in
  4-vCPU KVM: `results/e3-20261001T090607Z/`. The fixture does not migrate.
- Clean pipe V1/V2 provider and bounded frozen-map importer compile with
  Clang BPF. Effect-scoped route kernel `3edb90a78` built in isolated
  `.build/e3-demo1-kernel` (`results/e3-demo1-20261001/isolated-kernel-build.log`).
  V1 with seven L1 effect kfuncs loaded on its stock verifier in 4-vCPU KVM:
  `results/e3-provider-20261001T091921Z/`.
- Guest D_L kprobes on native pipe, shmem and tty file-operation entry points
  passed a real 4-vCPU KVM baseline fixture: pipe read/write=1/1, tmpfs
  read/write=1/1, tty write=1, plus expected releases;
  `results/e3-dl-20261001T091539Z/`. This proves probe sensitivity, not
  zero post-cutover entries. Probe code is in this lane for closure use.
- Next: load the effect-backed provider on that kernel; admit/publish V1,
  export live Linux state, import V2 with distinct layout, inject V3 migration
  fault, and run the BusyBox stream oracle. Then integrate E2 tmpfs and T tty
  components into the closure run and measure D_L=0 for all three classes.
