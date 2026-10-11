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

The [compiled entry/drain prototype](../../experiments/proto/compiled-entry-drain/README.md)
on 2026-10-11 adds actual stock-JIT entry exclusion around two helper bindings.
Its atomic closed bit and active count denied all 1,536 late attempts per
separate native/compiled guest. Closing alone left one held caller active:
all 16 such calls later used new A / original B after the second attachment
failed, and retained A's state change through binding rollback. In all 16
controls, finishing the caller and observing count zero before publication
preserved original/original results and unchanged state through rollback.
Reopened original calls and later successful new calls worked in every trial.
The 96 completed calls / 192 helper calls per guest matched, with zero local,
count, gate or timeout errors and 97 unchanged-budget stock admissions.
Raw `results/proto-compiled-entry-drain-20261011-03/`; its linked analysis and
CSVs retain host-only naming failures in attempts `-01/` and `-02/` too.

This compiled diagnostic uses per-entry atomic accounting and a native test
pause. It does not establish the zero-cost ordinary-call target, an entirely
compiled runtime or arbitrary entry/closure races, nested and sleeping calls.
The recurrence is closure without completion of an already admitted call;
the old call need not sleep to expose that separation.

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
