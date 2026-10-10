# Closing entries excludes new readers but does not drain existing sleepers

The recorded failure or scope limit shows why closing entries excludes new readers but does not drain existing sleepers.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

Sixteen closed-entry drains over four native workers saw no mixed generation
or completion while closed (127,151 batches). Normal drain reached 10.02 ms;
a deliberately sleeping existing reader retained the old epoch for 97.77 ms.
Evidence: `results/px1-entry-gate-20261010a/console.log.gz`.

A gate addresses new-reader extension of a grace period, but old calls still
need a quiescent point. This native condition-variable gate uses per-batch
accounting and does not establish the zero-cost ordinary-call requirement
in `docs/design.md` Performance, nor a wall-time scheduling bound.

## Root cause

Closing admission cannot finish an already admitted sleeping call.

## Options and trade-offs

Entry gates cheaply stop new-reader extension but add per-batch accounting in this prototype. Existing sleepers need source restart/progress or eventual completion, with semantic and liveness effort. Design P5/P6 targets direct ordinary calls; native bounded timing does not prove that contract or stock-compiled runtime.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Close entries while an old reader sleeps and measure when it actually becomes quiescent.

## Related lessons

[switching proof scope](switching-proof-scope.md), [px1 entry restart partial effects](px1-entry-restart-partial-effects.md).
