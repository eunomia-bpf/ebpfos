# E3 status (2026-10-01)

- Works: host BusyBox pipe stream fixture, 30,000 ordered records, CRC32
  `f8225997`, PID/FD/OFD/inode identity at three checkpoints.
- Real 4-vCPU KVM baseline passes on K's direct image:
  `results/e3-20261001T075311Z/` (30,000 records, CRC32 `f8225997`,
  PID/FD/OFD/inode unchanged). Baseline has no cutover.
- Raw KVM diagnostics: `results/e3-20261001T074022Z/` (old image lacked
  `/proc` and futex), `results/e3-20261001T074221Z/` (revised fixture reached
  identity check; old image lacks procfs).
- Lane K is building `.build/kernel-K-substrate` directly; its `.config` has
  `PROC_FS`, `FUTEX`, `KCMP`, `DEVTMPFS`. E3's required fragment is
  `experiments/e3-replace/kernel.config`; K should merge it on rebuilds.
- Admission wrapper still rejects its existing credential provenance, but
  E3 will use K's direct image. No credentials were changed.
- Runtime API is appearing in `runtime/include/ebpfos_runtime.h`, but has no
  BusyBox pipe `file_operations` route; clean pipe schema is still absent.
- E3 now owns the generic ops-table route under `kernel/kernel/ebpfos/` and
  defined an abstract pipe byte-stream schema in `pipe-state.h` for C to adopt.
- Next: finish generated route, BPF state export, V1/V2/V3 package driver,
  then measure retired entries in a real 4-vCPU KVM run.
- No Linux-to-BPF cutover or rollback has been executed yet.
