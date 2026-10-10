# A verifier extension called widening with incompatible frame depths

Changing one verifier convergence rule can invalidate invariants assumed by its internal analysis helpers. A locally passing negative battery is not a proof that the modified verifier is safe.

## What happened

On 2026-09-29 [commit 42d2d38d](https://github.com/eunomia-bpf/ebpfos/commit/42d2d38d) records the custom backedge arm calling widen_imprecise_scalars with a shallower arriving state; a missing cur->frame[fr] caused a NULL fault at address 0x500. Historical kernel `98e6a0d47` limited widening to shared frames. The commit says upstream callers already enforced equal depth through states_equal. [The retrospective](../history/successor-retrospective.md) records the fork/budget detour and absent BusyBox success.

## Root cause

The new caller bypassed an existing precondition of widening. Fixing this NULL fault did not prove the alternate convergence analysis sound.

## Options and trade-offs

A local frame guard stops the observed crash but retains a separate verifier analysis with high maintenance and unproven semantic scope. More negative fixtures help find counterexamples, not establish safety. Faithful LLVM lowering and smaller complete units preserve the unchanged stock verifier at higher compiler effort; they fit today’s design and must still satisfy Linux semantics. No performance benefit was demonstrated by the fork.

## Decision and rule location

[AGENTS.md safety invariant](../../AGENTS.md) forbids verifier forks and budget increases; [design P2/P3](../design.md) owns static safety. The fork is retired; general stock admission remains open.

## Notice it early

Before adding any new internal caller, inspect every precondition its helper relied on. Treat a crash correction and finite negative controls as bounded evidence only; keep the actual verifier identity explicit.
