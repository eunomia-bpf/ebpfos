# U status (2026-10-03)

- Exact aligned per-CPU 64-bit add on a named BTF ksym or one field GEP
  compiles through the generic machine-import pass. Complete 1,015-function
  matching-image KVM set: 132 to 134 BPF objects, 19 to 19 stock-verifier
  admissions; no losses. Raw evidence:
  `results/u-busybox-add64-20261003/full/`; details:
  `BUSYBOX-PERCPU-ADD64.md`.
- Pipe-write slice remains 1/16 compiled and admitted. Dynamic per-CPU
  pointers loaded from mutable SRCU state still lack typed native import
  provenance; a direct current-CPU helper rewrite is unsafe there.
- Next: generated typed native imports for that provenance class, then
  rerun the slice and complete same-image set. No composed execution yet;
  arena compat isolation is not verification.
