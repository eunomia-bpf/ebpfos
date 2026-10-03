# U status (2026-10-03)

- Dead code elimination after callback specialization keeps BPF compilation
  at 156/990 and raises stock admissions from 52 to 53 in paired matching-image
  four-vCPU KVM runs. `notifier_call_chain` is the new pass. Raw:
  `results/u-busybox-dead-code-20261003/{control,full}/`; details:
  `BUSYBOX-DEAD-CODE.md`.
- APIC IPI import binding raises the complete matching-image BusyBox set
  from 156/990 compiled, 44 admitted to 156/990, 45 admitted. Both arms ran
  in real four-vCPU KVM; raw: `results/u-busybox-ipi-20261003/`; details:
  `BUSYBOX-IPI.md`. `native_smp_send_reschedule` now stops at pointer type.
- Generic pruning of unreachable copied native data now runs by default.
  On the complete matching-image KVM set, compilation stays 149 and stock
  admissions rise 21 to 22 (`count`). Raw:
  `results/u-busybox-prune-20261003/full/`;
  details: `BUSYBOX-PRUNE-DEFAULT.md`.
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
- Next: prioritize the remaining pipe-write slice in
  `experiments/m2-busybox-set/slice.md` with a generic lowering.
