# Moving the verifier frontier did not compile Linux

A single BPF unit for the Linux execve closure made every difficult Linux idiom the next admission barrier. Repairing the next rejection could look productive while moving further from automatic compilation with unchanged verifier semantics.

## What happened

The route ran from 2026-08-21 to its abandonment on 2026-10-01. The [retrospective](../successor-retrospective.md) records about 1,200 commits, a 14k-line provenance pass, an 18k-line bytecode packer and no passing BusyBox workload (0/5). The [phase record](../2026-06-to-09-phases.md) cites real scalar-component executions, the slab freepointer rejection at instruction 23522, task credential rejection at 108613, and nine call frames against the stock eight. [Removal commit 6c54c86](https://github.com/eunomia-bpf/ebpfos/commit/6c54c86) retired the route. Historical raw: `results/successor-gate-ab7bbbc2b-cf-20260929/`; the last gate failed before application execution.

On 2026-10-01 [522f8519](https://github.com/eunomia-bpf/ebpfos/commit/522f8519) replaced the compiler kernel's stock 1,000,000-instruction budget with **4,000,000**, kernel `8c22fefe7`. The old request stopped at 1,000,001 processed instructions; the modified checker reached 2,674,105 and rejected `R2 invalid mem access 'scalar'` at instruction 20334 (`errno=13`). Raw: `results/successor-gate-ab7bbbc2b-shift-20260930/kvm-compiler/stdout.log` and `results/successor-gate-ab7bbbc2b-4M-20261001/kvm-compiler/stdout.log`. This was a budget-modified checker, not acceptance under unchanged stock limits. The [contemporary implementation addition](https://github.com/eunomia-bpf/ebpfos/commit/522f8519) called finite state counts evidence of a bounded linear walk and called host reachability excluding subprogram 4394 from 119 role roots a proof independent of the pending gate. Those are historical claims, not proofs adopted here: a finite prefix at a cutoff cannot establish termination, and host reachability does not establish that the actual emitted role programs admitted or executed. The [retrospective](../successor-retrospective.md) records the launched `results/kvm-test-gate-ab7bbbc2b-20261001T052712Z/` gate's later package-role-bound failure and **0/5** BusyBox outcomes. Raising [guest RAM](../../lessons/verifier-memory-capacity.md) addressed a separate infrastructure failure; it could not repair that rejection or the product gap.

## Root cause

The retrospective identifies pointer type loss, loop complexity and call depth as successive barriers, followed by arena casts, budget increases and a verifier fork. Inference: frontier movement rewarded local admission work rather than the product conjunction of fidelity, stock admission and complete execution. Its claim that type annotation or erasure are the only exits is a historical diagnosis, not a theorem adopted here.

## Options and trade-offs

Keeping a giant closure preserves direct source calls but couples every rejection and grows verification cost. Bytecode rewriting can hide call structure; raised budgets and alternate analyses change the safety contract and are prohibited. Per-function LLVM units expose local failures and allow incremental work, but need real typed callees, closure accounting and faithful idiom lowerings. The latter takes compiler effort while fitting design P2–P4 and P9; no speedup has been established by this retrospective.

## Decision and rule location

[AGENTS.md safety invariant](../../../AGENTS.md) prohibits verifier weakening, budget raises, private execution engines and structure-hiding repairs. [Design Compilation and Measurement](../../../docs/design.md) specify per-function units and whole-image admission.

## Notice it early

Compare each proposed repair with the actual stock rule and Linux behavior; inspect the application oracle and closure-complete count, not just the first rejected instruction. A successful scalar probe does not establish an execve closure.

## Related lessons

[per function compilation](../../lessons/per-function-compilation.md), [arena confinement](arena-confinement.md), [whole image course correction](../../lessons/whole-image-course-correction.md).
