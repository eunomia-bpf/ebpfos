# E1 status (2026-10-01)

- Upstream Linux 7.1.8 built from kernel.org tarball; its `fs/pipe.c` is byte identical to pinned `kernel/fs/pipe.c`.
- Real 4-vCPU, 3072 MiB KVM admission run: `results/e1-upstream-tags2-20261001/guest.log`.
- Clang 18.1.3 BPF: poll and release reduced bodies load; read fails at 8193 jumps; write fails because a global BPF subprogram returns an arena pointer.
- This is a feasibility harness with no-op service stubs, not a componentizer or semantic implementation. Arena-SFI is isolation, not verification.
- Blocker sequence for read: scalar arena pointer → missing `arg:arena` → 8193-jump complexity.
- Blocker sequence for write: scalar arena pointer → missing `arg:arena` → arena return from global subprogram.
- Stopped after three distinct blockers on each admission oracle, as required by `AGENTS.md`.
- Next step: coordinator decides whether to redesign the carrier experiment; no `mm/shmem.c` run was attempted.
