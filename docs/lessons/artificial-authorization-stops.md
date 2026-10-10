# Project prompts stopped already-authorized implementation

A prompt or skill can impose coordinator-only roles, repeated preflights or blanket dirty-tree stops after the operator has authorized useful work. Reporting incompleteness then becomes an artificial stopping point.

## What happened

On 2026-09-08 [commit 85b4d1bf](https://github.com/eunomia-bpf/ebpfos/commit/85b4d1bf) removed artificial continuation restrictions and [commit 34b1dd81](https://github.com/eunomia-bpf/ebpfos/commit/34b1dd81) removed recent progress as an excuse to stop active delivery. [The operator’s 09-08 authorization](../user-instruction.md) explicitly supersedes earlier coordinator/local-model assignments and calls for repairing their owning prompts while preserving active work and genuine constraints. The exact user words remain there; these commits are instruction repairs, not BusyBox progress.

The [whole September 22 delivery retrospective](https://github.com/eunomia-bpf/ebpfos/blob/167f47dc/analysis/2026-09-22-ebpfos-busybox-delivery-error-retrospective.md), sections 6 and 8, attributed delay to global sole-writer serialization, broad file grants and repeated ABI/status reviews while the real `copy_strings` generator/package/harness crossing remained absent. Its stated outcome was P2 KUnit 38/38 and BusyBox 0/5, not completed application execution. This is the report's causal assessment, with no measured delay or before/after coordination speedup. It proposed narrower ownership around overlapping files and an executable outcome for each review. Today [AGENTS.md](../../AGENTS.md) coordinates a shared main checkout through explicit staged paths and committed state; it does not impose that old sole-writer policy. The current [implementation plan](../implementation.md) requires closure-complete compilation and stock admission before an eBPF kernel boot, so the historical small-crossing proposal does not replace today's scope or revive its native package/dispatcher architecture.

On October 1 [the E3 status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md) stopped under a three-distinct-blocker rule: first a disallowed kernel call, then an unfrozen state map, then a successfully loaded adapter whose pass token was split by printk. Raw `results/e3-provider-20261001T084437Z/`, `...T085235Z/`, `...T085302Z/`. The third was a reporting defect rather than another instruction-checker rejection. The record deliberately left publication, state transfer, migration, rollback and retired-entry measurements unexecuted. This is evidence of that historical stop, not a claim about what authorization the lane had beyond its recorded rule.

The complete September 25 [64500207 consolidation](https://github.com/eunomia-bpf/ebpfos/commit/64500207a798dae9102f2cdaa7f38ed7b0e70f65) collapsed accumulated dated instruction sections into a single precedence rule and one location per constraint. Its [whole revised AGENTS.md](https://github.com/eunomia-bpf/ebpfos/blob/64500207a798dae9102f2cdaa7f38ed7b0e70f65/AGENTS.md) makes coordinator/local-model roles a preference and allows any agent to implement within authorization. The [whole revised milestone skill](https://github.com/eunomia-bpf/ebpfos/blob/64500207a798dae9102f2cdaa7f38ed7b0e70f65/.agents/skills/ebpfos-milestone-delivery/SKILL.md) references AGENTS.md for product and Git constraints instead of restating them. These files were read as historical evidence, not invoked as today's skill. The consolidation supplies no measured coordination speedup, kernel run or BusyBox result.
## Root cause

Conflicting inherited workflow rules narrowed authorization and confused progress reports with completion. This interpretation is grounded in the explicit operator repair request.

In the E3 record, the attempt-count rule grouped failures from different phases and could stop after the provider had actually loaded. Inference: counting reported blockers substituted for deciding which concrete dependency still prevented the intended result. [E3 status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md).

## Options and trade-offs

Strict roles/gates can reduce collisions but also leave necessary work idle and manufacture approvals. Continuing within authorization, coordinating through committed state and honoring genuine external constraints costs judgment while preserving shared work. It changes neither Linux source nor verifier safety; documentation commits cannot be counted as application delivery or performance gains.

A bounded diagnostic can conserve time when its hypothesis is exhausted, but a blanket stop loses useful transport repair and integration work even after admission. Classifying each failed phase and continuing within today's authorized scope costs judgment; a genuine external constraint still blocks its dependent work. Neither more retries nor a recovered marker proves Linux fidelity, stock closure admission or speed. Current [AGENTS.md Precedence](../../AGENTS.md), rather than this old lane rule, owns continuation.

Duplicated rules can make a short procedure self-contained, but independent edits leave agents reconciling stale roles and permissions. One owning repository rule plus links reduces that divergence at modest documentation effort; the procedure must still preserve real Git, credential and safety constraints. This organization choice changes no Linux behavior or verifier acceptance and provides no performance measurement. Historical September 25 AGENTS.md permitted broader upstream-verifier work; that text is not current authorization. Today's [AGENTS.md Safety invariant](../../AGENTS.md) permits only the specifically approved typed-pointer-store extension and preserves stock budgets. [Consolidation evidence](https://github.com/eunomia-bpf/ebpfos/commit/64500207a798dae9102f2cdaa7f38ed7b0e70f65).
## Decision and rule location

[AGENTS.md Precedence and Rule hygiene](../../AGENTS.md) owns current authorization and one-place rules. The historical restrictions were superseded; this lesson introduces no new continuation policy.

September 25 chose one rule owner and a procedure-only skill; current [AGENTS.md Rule hygiene](../../AGENTS.md) owns that decision. When a role or permission appears in multiple prompts, compare their current owning rule before treating an old copy as a stop or authorization. The historical revision remains evidence of the repair, rather than a new rule added by this lesson. [Revised skill](https://github.com/eunomia-bpf/ebpfos/blob/64500207a798dae9102f2cdaa7f38ed7b0e70f65/.agents/skills/ebpfos-milestone-delivery/SKILL.md).
## Notice it early

For each stop, identify the current user instruction and real external dependency. Remove obsolete restrictions at their source and keep progressing on unaffected work.

Before counting a blocker, locate the failed phase and remaining prerequisite. Compare the actual load result with the shell verdict; report unexecuted integration as such rather than turning an old retry count into a current approval requirement. [E3 status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md).
