# A verifier extension called widening with incompatible frame depths

Changing one verifier convergence rule can invalidate invariants assumed by its internal analysis helpers. A locally passing negative battery is not a proof that the modified verifier is safe.

## What happened

On 2026-09-29 [commit 42d2d38d](https://github.com/eunomia-bpf/ebpfos/commit/42d2d38d) records the custom backedge arm calling widen_imprecise_scalars with a shallower arriving state; a missing cur->frame[fr] caused a NULL fault at address 0x500. Historical kernel `98e6a0d47` limited widening to shared frames. The commit says upstream callers already enforced equal depth through states_equal. [The retrospective](../history/successor-retrospective.md) records the fork/budget detour and absent BusyBox success.

The complete [kernel 98e6a0d47 patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/98e6a0d470e1e32d00ef68f914453e9c7a8f6c2f) retains RIP widen_imprecise_scalars+0x6d, R15=0, current frame 6 and allocated_stack offset 0x500. It changes the loop start to min(old->curframe, cur->curframe). The earlier [September 26 widening arm](https://github.com/eunomia-bpf/ebpfos-linux/commit/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e) calls widening after an unequal containment comparison, without the equal-depth precondition used by the upstream callers. This source review read both complete patches and the era-end helper; no raw crash stream or fixed KVM rerun is named by these commits. The mechanism's separate convergence/termination problem now lives in [loop widening](loop-widening-versus-termination.md).

## Root cause

The new caller bypassed an existing precondition of widening. Fixing this NULL fault did not prove the alternate convergence analysis sound.

## Options and trade-offs

A local frame guard stops the observed crash but retains a separate verifier analysis with high maintenance and unproven semantic scope. More negative fixtures help find counterexamples, not establish safety. Faithful LLVM lowering and smaller complete units preserve the unchanged stock verifier at higher compiler effort; they fit today’s design and must still satisfy Linux semantics. No performance benefit was demonstrated by the fork.

## Decision and rule location

[AGENTS.md safety invariant](../../AGENTS.md) forbids verifier forks and budget increases; [design P2/P3](../design.md) owns static safety. The fork is retired; general stock admission remains open.

## Notice it early

Before adding any new internal caller, inspect every precondition its helper relied on. Treat a crash correction and finite negative controls as bounded evidence only; keep the actual verifier identity explicit.
