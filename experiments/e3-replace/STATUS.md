# E3 status (2026-10-01)

- Repaired kernel route source deleted by K cleanup: `7dfec6199`; parent
  currently pins R's later `b19450ad7`, which contains that repair.
- `scripts/build-kernel-image.sh kernel 4` with E3 config fragment passed;
  source compile appears in `results/e3-repair-20261001/build.log`.
- Repaired image passed 4-vCPU KVM baseline: 30,000 BusyBox records,
  CRC32 `f8225997`, same PID/FD/OFD/inode for both pipe ends;
  `results/e3-20261001T082602Z/`.
- BTF read-only ring probe and `tee` byte snapshot passed a 4-vCPU KVM
  quiesced fixture: `results/e3-20261001T080547Z/`. It is not a live export.
- `generate-fops-route.py` validates the shared `file_operations` BTF
  read/write prototype. Draft `kernel/kernel/ebpfos/fops_route.c` compiles as
  a standalone object but is not linked or activated.
- Lane R now owns per-handle executor dispatch, quiesce and effects;
  E3 owns the generated ops table, `file->f_op` swap, and live oracle.
- Next: install generated routed table before BusyBox starts, serve Linux
  through it, gate and drain Linux calls at the V1 cutover, then publish
  V1/V2 and fault V3; verify retired-entry counters and stream in KVM.
- No live replacement or rollback has executed yet.
