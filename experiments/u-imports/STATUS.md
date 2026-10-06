# U status (2026-10-06)

- Phase: effect-idiom designs/pilots; no broad rollout.
  [Locking](../../docs/idioms/locking.md),
  [allocation/transfer](../../docs/idioms/allocation.md),
  [references](../../docs/idioms/reference-counts.md): designs written.

| Idiom | Real pilot functions | Compiled / admitted / running |
|---|---|---|
| Plain spin locks | ptrace_may_access, d_instantiate | 2 /0 /0, measured |
| Allocation/transfer | anon_pipe_put_page, anon_pipe_buf_release, fd_install | untested |
| References | __get_file_rcu, get_task_exe_file, put_pid | untested |

- New opt-in C++ pass: constant BTF member projections plus private linear
  plain-spin guards. C++ emits wrapper definitions and four standard kfunc IDs;
  existing L1 consumes one set. No kernel/verifier change or raised limit.
- Same-image control and guard version both compile 2 /admit 0: no count gain.
  Control: native lock permission. Guard: R1 must be referenced or trusted.
  **Zero moved past load.** BTF layout does not provide argument lifetime.
- Separate four-vCPU KVM diagnostic: balanced guard admitted; missing release,
  double release, task-to-guard cast and use after release rejected. C++ rejects
  an invalid member projection. Diagnostics are not real-function admissions.
- Real-function composition: 0 bound /0 compiled calls /0 running; identical
  native output with no substitution. Locking design remains unproven.
- Next: borrowed native-argument handoff via the active typed invocation,
  with null/type/lifetime contracts. No arbitrary-address trusted caster.
  Then check remaining native effects and counted-call fault exits before rollout.
- Raw: results/u-spin-pilots-2d3e-20261006.tar.gz; source pin 2d3e88d9f,
  LLVM 18.1.3, unchanged stock verifier, four-vCPU KVM. Reproducible driver:
  experiments/u-imports/run-spin-pilot.py. One native build cache reused:
  .build/u-effect-active/work/native/kernel-build/.
- Latest full matching composed round remains R e8e: 839 compiled /26
  admitted /23 running. This step adds +0 admitted /+0 running. Current
  canonical 2d3e has 1,012 roots; no new full-cohort result inferred.
- Historical raw: results/u-argument-writes-6531-20261006.tar.gz,
  results/u-fixed-memory-e8e-20261006.tar.gz (canceled, no KVM),
  results/u-effect-designs-2d3e-20261006.tar.gz. Unlanded extent rule reverted.
