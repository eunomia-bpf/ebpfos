# U status (2026-10-03)

- Exact per-CPU compare-exchange64 plus paired preemption-thunk PHI lowering
  raises the complete matching-image KVM set from 147 to 148 BPF objects;
  stock-verifier admissions stay 21. `try_release_thread_stack_to_cache`
  now compiles but its atomic write to `bpf_this_cpu_ptr` is rejected as
  `rdonly_mem`. Raw: `results/u-busybox-cmpxchg64-20261003/final/`;
  details: `BUSYBOX-CMPXCHG64.md`.
- Exact x86 hweight64 alternative lowering now uses LLVM `ctpop.i64` and
  removes only paired `rsp` register operations. Complete same-image KVM
  set: 147 to 147 BPF objects, 21 to 21 stock-verifier admissions. Its ten
  first-blocked roots retain other unmapped closure forms. Raw evidence:
  `results/u-busybox-hweight64-20261003/full/`; details:
  `BUSYBOX-HWEIGHT64.md`.
- The exact preemption-enable thunk and its paired `rsp` register operations
  are now removed when native `bpf_preempt_enable()` takes over scheduling.
  On the complete 1,021-function matching-image KVM set: 130 to 147 BPF
  objects, 20 to 21 stock-verifier admissions; no losses. Raw evidence:
  `results/u-busybox-preempt-thunk-20261003/final/`; details:
  `BUSYBOX-PREEMPT-THUNK.md`.
- `get_pid_task` is the new admission. The pipe-write slice rises from 1/16
  to 3/16 BPF compiled (`_raw_spin_trylock`, `_raw_spin_unlock`) and remains
  1/16 admitted. These are synthetic-entry loads, not live replacement.
- `call_timer_fn` now passes preflight but a retained x86 per-CPU increment
  still blocks BPF emission. The earlier decrement clears the first blocker
  for 17 roots, including `anon_pipe_write`; see `BUSYBOX-PERCPU-DEC32.md`.
  Pipe-write slice remains 1/16 compiled and admitted.
- `irq_enter_rcu` is the new object. Its extracted `init_stack` external
  cannot be resolved from guest BTF, so it does not reach verifier analysis.
  The earlier 64-bit add result was 132 to 134 BPF and 19 to 19 admissions
  on a separate 1,015-function image; see `BUSYBOX-PERCPU-ADD64.md`.
- Dynamic per-CPU pointers loaded from mutable SRCU state still lack typed
  native import provenance. Arena compat isolation is not verification.
- Next: prioritize a generic writable typed per-CPU import or another safe
  sole-closure blocker, then rerun the complete same-image set.
