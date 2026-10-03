# U status (2026-10-03)

- Latest matching-image BusyBox set: 161/993 BPF compilations, 61/993
  stock-verifier admissions, 0/0 change from typed per-CPU width lowering.
  117 selected roots reached later blockers; five cleared preflight but failed
  BPF emission. Raw: `results/u-busybox-percpu-widths-20261003/full/`;
  details: `BUSYBOX-PERCPU-WIDTHS.md`.
- Prior controlled matching-image BusyBox set: 161/993 BPF compilations and
  61/993 stock-verifier admissions, 0/0 change from generic runtime-pointer
  symbol lowering. Five selected roots reached later blockers; `vfs_read`
  now stops at LLVM indirect `callx`, `vfs_write` at `__schedule` per-CPU
  access. Raw: `results/u-busybox-runtime-20261003/{full,target}/`;
  details: `BUSYBOX-RUNTIME-POINTER.md`.
- Prior controlled matching-image BusyBox set: 161/993 BPF compilations and
  61/993 stock-verifier admissions, +1/+1 from generic kernel nofault read
  lowering. New pass: `copy_from_kernel_nofault`. Raw:
  `results/u-busybox-nofault-20261003/{full,target}/`; details:
  `BUSYBOX-KERNEL-NOFAULT-READ.md`.
- Prior typed per-CPU OR32 round moved 50 selected roots to their next
  blocker but changed counts 0/0. Raw:
  `results/u-busybox-percpu-or32-20261003/{full,target}/`; details:
  `BUSYBOX-PERCPU-OR32.md`.
- Prior exact notrace preemption thunk round changed counts 0/0; focused
  `rcu_is_watching` outside the selected set loaded in four-vCPU KVM. Raw:
  `results/u-busybox-notrace-20261003/{full,target}/`; details:
  `BUSYBOX-NOTRACE-THUNK.md`.
- Prior IRQ pair round increased the same set from 159/59 to 160/60 through
  preflight candidate classification. Raw:
  `results/u-busybox-irqpairs-20261003/full/`; details: `BUSYBOX-IRQ-PAIRS.md`.
- The new admission's object is byte-identical with a no-op IRQ pass using
  the same form table. The generic paired lowering separately passed a real
  four-vCPU guest verifier probe. The pipe-write slice remains 4/16 BPF,
  1/16 admitted; per-CPU slowpath asm and the indirect callback remain.
- Previous U byte compare-exchange result: 159/993 and 59/993, raw
  `results/u-busybox-cmpxchg8-20261003/candidate/`, kernel `a3b0d77f4`.
- Synthetic load admission is not live replacement; arena compat isolation
  is not verifier admission. Next: target the dominant typed per-CPU blocker
  in the complete pipe-write path, using the matching image and stock verifier.
