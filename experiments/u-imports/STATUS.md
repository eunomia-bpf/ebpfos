# U status (2026-10-02)

- Matching-image BusyBox metric: 998 exact joins in a real four-vCPU KVM
  trace; generic machine imports move 100 to 103 BPF objects and 14 to 16
  stock-verifier admissions with no lost admissions.
- Raw trace, compiler rows and guest logs:
  `results/u-busybox-main-20261002/`; result and limitations:
  `experiments/u-imports/BUSYBOX-MACHINE.md`.
- Ordered/raw TSC and CPU-feature alternatives are lowered before BPF
  retargeting; generated declarations retain BTF type metadata. Kernel
  wrappers are generic machine effects, never subsystem hooks.
- Five ordered-TSC closures still stop at unsupported 128-bit multiply/shift;
  `__tlb_gather_mmu` stops at unrelated `init_stack` BTF resolution.
- Earlier U coverage: 149/346 original imports defined by linked C/closed
  leaves in P's 37-object set; `results/u-imports-donor-c-20261002/`.
- Next: coordinate generic wide arithmetic lowering, then remeasure the same
  executed set. No live takeover or `D_L` reduction. Synthetic admission is
  not execution; arena compat provides isolation, not verification.
