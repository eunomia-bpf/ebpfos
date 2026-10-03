# U status (2026-10-03)

- Latest matching-image BusyBox run: 228/993 BPF compilations and 61/993
  stock-verifier admissions, versus the frozen 229/61 control (-1/0).
  Generic x86 unsigned `mull %edx` lowering clears 1,802
  `__const_udelay` preflight closure records, but exposes other forms and
  adds no admission. `_raw_read_lock` lost codegen on an x86 `incl %gs:`
  form; its closure contains no `mull`, and the cause is unresolved.
  Raw: `results/u-busybox-mul32-20261003/full/`; details:
  `BUSYBOX-MUL32.md`. Pipe-write slice remains 4 compiled, 1 admitted.
- Prior wide multiply-shift round: 229/993 compiled, 61/993 admitted,
  0/0 change in its own paired test. Raw:
  `results/u-busybox-wide-shift-20261003/`;
  details: `BUSYBOX-WIDE-SHIFT.md`.
- The paired baseline uses the current committed U machine pass. Its 229
  compilations exceed the older pinned-U 161/993 set; admissions remain 61.
  The pipe-write slice still lacks a complete compiled and admitted path.
- Prior typed per-CPU width rule moved 117 selected first blockers and cleared
  five preflight checks, but changed counts 0/0. Raw:
  `results/u-busybox-percpu-widths-20261003/full/`; details:
  `BUSYBOX-PERCPU-WIDTHS.md`.
- Prior runtime pointer rule moved five selected first blockers, 0/0 counts.
  Raw: `results/u-busybox-runtime-20261003/full/`; details:
  `BUSYBOX-RUNTIME-POINTER.md`.
- Prior nofault read rule added one compiled and admitted root: 160/60 to
  161/61. Raw: `results/u-busybox-nofault-20261003/full/`; details:
  `BUSYBOX-KERNEL-NOFAULT-READ.md`.
- Synthetic-entry admissions are not live replacement; arena compatibility
  provides isolation, not verifier admission. Next: the highest-ranked
  remaining generic x86 form that can move the pipe-write slice or admissions.
