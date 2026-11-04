# Loop convergence was moved into a project-specific verifier arm

A loop-carried scalar can prevent the verifier's abstract states from converging even when the source keeps executing useful work. Changing how the checker widens or prunes those states changes admission semantics; convergence alone does not establish source termination or faithful compiled execution. [September 26 kernel patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e).

## What happened

On September 26 at 20:45 UTC, kernel [a673b1cc7](https://github.com/eunomia-bpf/ebpfos-linux/commit/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e) reported an E2BIG failure after 8,193 jumps. It attributes one state per iteration to a loop scalar marked precise when used at the branch, causing maybe_widen_reg to skip it. Parent [29d7c436](https://github.com/eunomia-bpf/ebpfos/commit/29d7c436d13a4a3446c6b759ddaec511c6953e10) pinned that kernel on September 27. The whole patch adds a path only for ebpfos_component/ebpfos_invariants: clear scalar precision on both compared states, widen the arriving state and retry containment. On a miss it records a new state for rechecking instead of mutating the old head and pruning. Neither commit identifies the failing raw directory or a new KVM success; these failure and causality statements remain attributed.

The patch explicitly separates its intended memory-safety invariant from termination. The [era-end helper](https://github.com/eunomia-bpf/ebpfos-linux/blob/ab7bbbc2b7b5517663302d9c42119c93e1439293/kernel/bpf/verifier.c), maybe_widen_reg, skips precise or equal scalars and otherwise makes the arriving scalar unknown. The same file's iterator commentary requires next eventually return NULL and remain exhausted. Reusing a helper from that protocol does not establish that contract for arbitrary kernel loops. The subsequent [frame-depth crash](verifier-extension-frame-invariant.md) exposes an independent helper precondition violated by the new caller.

## Root cause

The reported loop advanced a scalar range beyond the retained head instead of reaching the existing comparison's containment relation. The historical fix added a privileged project-specific convergence analysis rather than expressing the source within the unchanged stock analysis. Its comments explain why widening an already checked head and immediately pruning would miss checking the body for the larger range; they do not prove the implemented alternate analysis sound or the source terminating. [Complete change](https://github.com/eunomia-bpf/ebpfos-linux/commit/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e).

## Options and trade-offs

Preserving a visible stock refusal gives honest feedback but leaves compilation incomplete. Generic LLVM lowering can retain source-derived progress and memory relations through stock-supported iteration, or use faithful compiled continuations carrying every live value, effect and context; this requires compiler/runtime work and may increase code or re-entry cost. An arbitrary iteration cap is simpler but can truncate Linux work. The historical widening arm seeks cheaper convergence but changes the checker target, requires maintaining precision/pruning/frame invariants and leaves termination separate. Increasing jump or instruction budgets changes the admission target too. Both checker changes are excluded today; no measured performance gain or general source equivalence follows from the patch. [Historical mechanism](https://github.com/eunomia-bpf/ebpfos-linux/commit/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e), [Design Compilation, Verification and Execution](../../docs/design.md).

## Decision and rule location

September 27 adopted the modified-kernel pin; that fork is retired. Current [AGENTS.md Safety invariant](../../AGENTS.md) excludes project-specific verifier analyses and budget changes. Its specifically approved typed-pointer-store rule does not authorize this convergence arm. Faithful loop compilation and stock closure admission remain **open** under [the design](../../docs/design.md); this archival lesson adopts no new widening rule.

## Notice it early

Name the exact checker and failure phase before calling a loop admissible. Inspect whether a scalar is precise, what state is widened, and whether the body is checked for the resulting range. Keep progress/termination, memory safety and actual source effects separate; finite states or a reached complexity limit prove none by themselves. The [historical patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e) states those separate obligations; proposed controls are not executed evidence here.
