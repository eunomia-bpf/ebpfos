# U status (2026-10-03)

- Generic typed per-CPU 64-bit store now joins 32-bit decrement and
  32/64-bit adds. On the latest complete 1,021-function
  matching-image KVM set: 130 to 130 BPF objects, 20 to 20 stock-verifier
  admissions; no losses. Raw evidence:
  `results/u-busybox-write64-20261003/full/`; details:
  `BUSYBOX-PERCPU-WRITE64.md`.
- The store advances three selected roots' first preflight blocker, while
  `fpregs_mark_activate` next reaches an unmapped byte atomic. The prior
  decrement clears the first blocker for 17 roots, including
  `anon_pipe_write`; see `BUSYBOX-PERCPU-DEC32.md`. Pipe-write slice remains
  1/16 compiled and admitted.
- `irq_enter_rcu` is the new object. Its extracted `init_stack` external
  cannot be resolved from guest BTF, so it does not reach verifier analysis.
  The earlier 64-bit add result was 132 to 134 BPF and 19 to 19 admissions
  on a separate 1,015-function image; see `BUSYBOX-PERCPU-ADD64.md`.
- Dynamic per-CPU pointers loaded from mutable SRCU state still lack typed
  native import provenance. No composed compiled execution yet; arena
  compat isolation is not verification.
- Next: resolve the generic x86 register operation class reached by the
  pipe-write slice, then rerun the complete same-image set.
