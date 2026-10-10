# Partial migrations require unpublished storage or undo

The recorded failure or scope limit shows why partial migrations require unpublished storage or undo.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

Four injected failures after 0, 1, 33,333 and 99,999 staged objects preserved
all bytes of 100,000 old objects and the old call binding; 17,689,313 old
calls followed. An in-place negative control changed 33,333 objects.
Evidence: `results/px1-rollback-20261010a/console.log.gz`.

A reader-favoring shared access lock took up to 509.27 ms to acquire despite
exclusive work taking at most 17.59 ms. This is a liveness concern for
migration, separate from rollback correctness. `docs/design.md` Safety owns
the rollback requirement; this checks unpublished local state, not external
effects or pointer relocation.

## Root cause

The in-place negative control made partial writes visible before a failed migration could commit.

## Options and trade-offs

Shadow/unpublished storage consumes memory and copying but leaves old state intact. In-place changes need an undo plan and protected observers, with greater rollback effort. Fair drain is a separate liveness obligation; native lock timings do not prove compiled stock admission or zero ordinary-call cost. These choices fit P4/P5.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Inject failures at several migration offsets and test both state bytes and old dispatch after abort.

## Related lessons

[switching rollback state](switching-rollback-state.md), [px1 btf migration quiescence](px1-btf-migration-quiescence.md).
