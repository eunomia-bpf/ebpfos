# A timed loop guard could skip Linux work

Termination within a time slice does not establish completion of a Linux traversal. Timing a loop’s average iteration rate cannot prove that every valid input finishes before that slice expires.

## What happened

On 2026-09-19 [commit 1cc9b692](https://github.com/eunomia-bpf/ebpfos/commit/1cc9b692) admitted a may_goto arena-walk probe but did not execute it successfully. [commit 27ceda66](https://github.com/eunomia-bpf/ebpfos/commit/27ceda66) corrected a probe-ordering EBADF and measured 141,883,276 iterations: the x86 counter refreshed until a roughly quarter-second deadline. It explicitly identified skipped wake_up_var waiters as a semantic risk. [commit 5bd7f588](https://github.com/eunomia-bpf/ebpfos/commit/5bd7f588) withdrew the arena_bytes/8 bound and the mustprogress termination claim. Raw: `results/maygoto-bound-probe-kvm-20260919/`; this was a bounded probe, not a Linux wake-path execution.

The whole [September 6 semantic review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md), retained until [October 1 successor removal](https://github.com/eunomia-bpf/ebpfos/commit/6c54c861), found a pointer-PHI/load/backedge recognizer requiring llvm.loop.mustprogress without establishing a numeric trip bound or finite acyclic traversal. It gave a volatile self-link as a counterexample to treating observable progress as termination. Checking one iteration or finding an SCC likewise did not establish later-iteration safety or completion. This was a source/design review with no new KVM run; the September 19 withdrawal above later explicitly removed the mustprogress termination claim. The review's candidate extension of the Linux verifier was historical authorization, not today's stock-verifier rule.

## Root cause

The first proposal equated verifier termination with the source operation’s completion. Neither arena capacity nor an optimization hint proved distinct-node traversal.

The review distinguishes LLVM's observable-progress promise from finite termination: volatile interaction can satisfy the former while a traversal continues forever. Inference: an optimizer condition and a graph-cycle description were promoted into a source termination argument they did not supply. [Whole semantic review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Options and trade-offs

A time guard offers bounded admission and predictable scheduling cost but can omit wakeups. A trip cap has the same fidelity problem without a source-derived bound. Faithful compiled continuations must retain the cursor, resources and effects until all work completes; they add state and re-entry cost while fitting the current design. No Linux throughput benefit was established.

A source-derived finite count or a valid stock iterator contract can bound actual work, but its limits and persistent-NULL behavior must preserve the source. A closed memory-safety invariant can support reasoning about repeated operations without establishing eventual CAS success, lock release or scheduler fairness. A deadline or arbitrary bound supplies an exit while potentially omitting Linux work. Faithful compiled steps require retained progress/resources and the actual context; injecting a yield inside a lock/IRQ/RCU region is not a generic fix. Reusing or extending verifier invariant analyses was considered in the old review, but custom ordinary-loop acceptance is excluded by today's [AGENTS.md](../../AGENTS.md). No performance claim follows from the review. [Historical review and alternatives](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Decision and rule location

[Design Execution/P4](../design.md) owns faithful bounded steps; [AGENTS.md](../../AGENTS.md) forbids verifier-budget fixes. The timed-traversal proposal was withdrawn; general continuation remains open.

## Notice it early

Test inputs beyond the slice and quantum, under contention as well as an isolated CPU. Compare every waiter/effect, not merely termination or a small positive count.

Distinguish observable interaction, memory safety, finite source work and eventual scheduling progress. Try a volatile self-link and a second-iteration invalid access before calling a loop annotation or one checked iteration a termination proof. Preserve lock/IRQ/RCU obligations at each continuation. [Discriminating review examples](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).
