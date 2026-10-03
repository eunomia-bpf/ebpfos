# U status (2026-10-03)

- Generic typed per-CPU adds now cover 32- and 64-bit forms on aligned,
  named BTF globals or one field GEP. On the latest complete 1,021-function
  matching-image KVM set: 129 to 130 BPF objects, 20 to 20 stock-verifier
  admissions; no losses. Raw evidence:
  `results/u-busybox-add32-20261003/full/`; details:
  `BUSYBOX-PERCPU-ADD32.md`.
- `irq_enter_rcu` is the new object. Its extracted `init_stack` external
  cannot be resolved from guest BTF, so it does not reach verifier analysis.
  The earlier 64-bit add result was 132 to 134 BPF and 19 to 19 admissions
  on a separate 1,015-function image; see `BUSYBOX-PERCPU-ADD64.md`.
- Pipe-write slice remains 1/16 compiled and admitted. Dynamic per-CPU
  pointers loaded from mutable SRCU state still lack typed native import
  provenance. No composed compiled execution yet; arena compat isolation
  is not verification.
- Next: generic typed native import provenance for dynamic per-CPU fields,
  then rerun the slice and complete same-image set.
