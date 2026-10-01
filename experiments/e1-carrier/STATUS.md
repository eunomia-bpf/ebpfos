# E1 status (2026-10-01)

- Upstream Linux 7.1.8 built from kernel.org tarball; its `fs/pipe.c` is byte identical to pinned `kernel/fs/pipe.c`.
- Real 4-vCPU, 3072 MiB KVM admission run: `results/e1-upstream-tags2-20261001/guest.log`.
- Clang 18.1.3 BPF: all four reduced bodies now load. Read pass: `results/e1-phase2-read-outline-tags-20261001/guest.log` (537 processed insns); write pass: `results/e1-phase2-write-static-20261001/guest.log` (3730).
- This is a feasibility harness with no-op service stubs, not a componentizer or semantic implementation. Arena-SFI is isolation, not verification.
- Blocker sequence for read: scalar arena pointer → missing `arg:arena` → 8193-jump complexity.
- Blocker sequence for write: scalar arena pointer → missing `arg:arena` → arena return from global subprogram.
- The former three-blocker stop rule was removed; phase 2 work is in progress.
- Next: one joint KVM gate with detailed verifier metrics, then replace diagnostic stubs with real services where available.
