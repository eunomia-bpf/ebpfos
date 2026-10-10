# A timed loop guard could skip Linux work

Termination within a time slice does not establish completion of a Linux traversal. Timing a loop’s average iteration rate cannot prove that every valid input finishes before that slice expires.

## What happened

On 2026-09-19 [commit 1cc9b692](https://github.com/eunomia-bpf/ebpfos/commit/1cc9b692) admitted a may_goto arena-walk probe but did not execute it successfully. [commit 27ceda66](https://github.com/eunomia-bpf/ebpfos/commit/27ceda66) corrected a probe-ordering EBADF and measured 141,883,276 iterations: the x86 counter refreshed until a roughly quarter-second deadline. It explicitly identified skipped wake_up_var waiters as a semantic risk. [commit 5bd7f588](https://github.com/eunomia-bpf/ebpfos/commit/5bd7f588) withdrew the arena_bytes/8 bound and the mustprogress termination claim. Raw: `results/maygoto-bound-probe-kvm-20260919/`; this was a bounded probe, not a Linux wake-path execution.

## Root cause

The first proposal equated verifier termination with the source operation’s completion. Neither arena capacity nor an optimization hint proved distinct-node traversal.

## Options and trade-offs

A time guard offers bounded admission and predictable scheduling cost but can omit wakeups. A trip cap has the same fidelity problem without a source-derived bound. Faithful compiled continuations must retain the cursor, resources and effects until all work completes; they add state and re-entry cost while fitting the current design. No Linux throughput benefit was established.

## Decision and rule location

[Design Execution/P4](../design.md) owns faithful bounded steps; [AGENTS.md](../../AGENTS.md) forbids verifier-budget fixes. The timed-traversal proposal was withdrawn; general continuation remains open.

## Notice it early

Test inputs beyond the slice and quantum, under contention as well as an isolated CPU. Compare every waiter/effect, not merely termination or a small positive count.
