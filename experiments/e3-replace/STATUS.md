# E3 status (2026-10-01)

- Repaired kernel route source deleted by K cleanup: `7dfec6199`; parent
  currently pins R's later `b19450ad7`, which contains that repair.
- `scripts/build-kernel-image.sh kernel 4` with E3 config fragment passed;
  repaired source compile appears in `results/e3-repair-20261001/build.log`.
- Generated route and f_op swap pushed as kernel `ae5b98dad`, pinned by
  parent `f456aa7`. The later routed build log is
  `results/e3-repair-20261001/routed-build.log` (shared checkout also held
  lane R's uncommitted effect-service work at build time).
- Routed Linux 4-vCPU KVM run `results/e3-20261001T083759Z/`: 30,000 ordered
  BusyBox records, CRC32 `f8225997`, stable PID/FD/OFD/inode, with 30,000
  counted Linux route entries on both pipe ends. No BPF cutover yet.
- Repaired image passed 4-vCPU KVM baseline: 30,000 BusyBox records,
  CRC32 `f8225997`, same PID/FD/OFD/inode for both pipe ends;
  `results/e3-20261001T082602Z/`.
- BTF read-only ring probe and `tee` byte snapshot passed a 4-vCPU KVM
  quiesced fixture: `results/e3-20261001T080547Z/`. It is not a live export.
- `generate-fops-route.py` validates the shared `file_operations` BTF
  read/write prototype. The generated method set is linked and activated.
- Lane R now owns per-handle executor dispatch, quiesce and effects;
  E3 owns the generated ops table, `file->f_op` swap, and live oracle.
- Next: integrate lane R's effect scope and lane C's provider; gate and drain
  Linux calls at the V1 cutover, then publish
  V1/V2 and fault V3; verify retired-entry counters and stream in KVM.
- No live replacement or rollback has executed yet.
