# The launch closure exceeded the stock BPF call depth

A source call graph that compiles is not necessarily callable under the stock BPF frame limit. Reducing a generator’s depth count is also different from obtaining verifier admission of faithful compiled source.

## What happened

On 2026-09-29 [85f01a6](https://github.com/eunomia-bpf/ebpfos/commit/85f01a6) stopped the BusyBox launch producer at nine frames against the pinned upstream limit of eight. On 09-30 [3930037](https://github.com/eunomia-bpf/ebpfos/commit/3930037) enumerated entry-adapter → kernel_execve → alloc_bprm → free_bprm → mmput → exit_mmap → mas_find → mas_state_walk → compiler-barrier leaf. Its “irreducible” classification described the generator’s available reductions, not a proof that every faithful compiler transformation is impossible. Raw: `results/successor-gate-ab7bbbc2b-cf-20260929/` and `results/successor-gate-ab7bbbc2b-cf9-20260930/`. [e40a3a1](https://github.com/eunomia-bpf/ebpfos/commit/e40a3a1) then rewrote selected pseudo-calls into jump/return slots and measured eight frames. Its host compiler passed static checks but stopped at arena-map creation with EPERM; the recorded 504 tests and bounded graph measurement were not a stock KVM verifier run. Raw: `results/successor-gate-ab7bbbc2b-bridge-20260930/`.

## Root cause

The entry adapter and terminal leaf each consumed a frame in the emitted closure. The compiler’s then-available pointer-projection reductions did not touch this path. The apparent repair changed emitted control structure, while the host lacked the capability needed to reach admission; these are separate constraints reported in the commits.

## Options and trade-offs

Raising the stock frame limit changes the admission target and is excluded. Ordinary source/IR compilation can inline or eliminate a genuinely redundant adapter while preserving calls, effects and context; this increases compiler effort and can increase code size or verifier complexity. Splitting a real continuation requires transporting all live values and resources and preserving source ordering. The historical bytecode bridge reduced a measured count cheaply, but rewriting bytecode to hide call structure is excluded today. None of these alternatives has a measured end-state performance result in this evidence.

## Decision and rule location

The September generator reported its local depth blocker resolved, with KVM admission still pending. That bytecode route is retired: [AGENTS.md Safety invariant](../../AGENTS.md) forbids structure-hiding rewrites and budget increases; [design Compilation/P2–P4](../design.md) requires faithful compiled closure and stock admission. General source-call closure within stock limits remains open.

## Notice it early

Count the final emitted call graph including adapters and effect leaves before requesting a load. Preserve the exact deepest chain, label a generator refusal separately from a verifier rejection, and retain the raw matching-image KVM result before crediting admission.
