# Equivalent loop counts lost verifier index bounds

A transformation can preserve the number of source iterations while changing the abstract facts the stock verifier uses to bound memory accesses.

## What happened

The 2026-10-07 [exact-count idiom](../idioms/exact-loop-counts.md) records SHA pointer-end normalization and a backward-copy regression: replacing its scalar remaining-count test led to offset -1 rejection in `results/p-asm-copy-chain-20261007/bpf-verifier.log`. The [P iterator archive](../history/2026-10-10-p-planner-rounds.md) records `reusable_anon_vma` losing bounds when an iterator-loaded scalar rebuilt a source PHI. [U history](../history/2026-10-10-u-imports-rounds.md) separately records overbroad LCSSA cleanup.

## Root cause

Inference: exact arithmetic equivalence did not preserve verifier-visible correlations between cursor, count and index. The actual verifier facts, not just loop trip count, determined admission.

## Options and trade-offs

Normalizing every loop is simple but can regress existing scalar proofs. Restricting exact-count rewriting to address-derived exit tests preserves useful source scalar branches with analysis effort. Static exact counts preserve semantics; arbitrary caps do not. Resumable unbounded work requires a compiled continuation with unchanged effects and context. These choices fit P3/P4; compare stock outcomes and measure re-entry cost.

## Decision and rule location

[Exact-count idiom](../idioms/exact-loop-counts.md) states the supported subset; [implementation](../implementation.md) requires regression repair first.

## Notice it early

Compare bounds at every memory access before and after a loop rewrite. Test backward copies, early exits, modular counts and empty inputs.

## Related lessons

[regressions before new rules](regressions-before-new-rules.md), [loop caps short io](loop-caps-short-io.md), [pointer roundtrip origin](pointer-roundtrip-origin.md).
