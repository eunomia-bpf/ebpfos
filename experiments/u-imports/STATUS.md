# U status (2026-10-03)

- Exact x86 get-user lowering through `bpf_probe_read_user` raises the
  complete matching-image KVM set from 148 to 149 BPF objects; stock
  admissions stay 21. `count` reaches libbpf but copied native data needs
  BTF imports. Raw: `results/u-busybox-getuser-20261003/full/`;
  details: `BUSYBOX-GET-USER.md`.
- Typed per-CPU compare-exchange64 plus paired preemption-thunk PHI
  lowering earlier raised compilation 147 to 148; admissions stayed 21.
  The new atomic write is rejected on `rdonly_mem`. Raw:
  `results/u-busybox-cmpxchg64-20261003/final/`;
  details: `BUSYBOX-CMPXCHG64.md`.
- The x86 hweight64 alternative now lowers to LLVM `ctpop.i64`; the
  complete set stayed 147 compiled and 21 admitted because ten affected
  roots had other unmapped closure forms. Raw:
  `results/u-busybox-hweight64-20261003/full/`.
- The paired preemption-enable thunk lowering raised compilation 130 to
  147 and admission 20 to 21; pipe-write slice reached 3/16 compiled,
  1/16 admitted. Raw: `results/u-busybox-preempt-thunk-20261003/final/`.
- All admissions above are synthetic-entry loads, not live replacement.
  Arena compat isolation is not verification.
- Next: generic native import binding for copied kernel data or a safe
  sole-closure machine form, measured on the complete same-image set.
