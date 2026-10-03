# U status (2026-10-03)

- Latest controlled matching-image BusyBox pair: 229/993 BPF compilations,
  61/993 stock-verifier admissions in both runs. The generic variable wide
  multiply shift rewrote 12 selected roots but changed totals 0/0.
  `update_rq_clock` newly compiled; its synthetic-entry pointer is rejected
  by the verifier. Raw: `results/u-busybox-wide-shift-20261003/`;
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
  provides isolation, not verifier admission. Next: the remaining generic
  per-CPU and x86 inline-assembly blocker in the pipe-write closure.
