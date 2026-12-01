# Partial migrations require unpublished storage or undo

The recorded failure or scope limit shows why partial migrations require unpublished storage or undo.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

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

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

The L5 stopped-snapshot adapter had a related alias failure: a second target
could start inside the first target's allocation. The host reproduction accepted
that population and the second commit overwrote part of the first converted
record. Bounds on each copy and a backup per target did not make those writes
independent. `epoch_snapshot.h` now rejects overlapping full allocator spans
before snapshotting the proposed target; grouped source adapters provide all
previously prepared populations to the same check. Field bounds alone would
miss overlap in the spare capacity cleared at commit or restored on failure.
The focused Native/verified-callback KVM cases exercise refusal before commit,
unchanged live bytes, normal adjacent objects, current-value reversal and
address reuse. The overlap checks belong to Native link/update preparation,
not ordinary source calls. A further host case made the backup itself alias the live object: commit
then destroyed the saved value, so restore could not recover it. The optional
collection phase now enumerates every supplied population before
`epoch_capture.h` validates source and backup data buffers and copies values.
This matters across populations: eager copying can damage a later population
before its overlap is even discovered. Capture and rollback readiness remain
separate, so an early prepare failure never restores an unvisited population.
Private Native control storage, lifetimes, valid allocation extents, complete
populations, converted-output separation and distinct virtual aliases remain
contracts.
`results/v-l5-population-spans/` and the [workstream CSV](../experiments/v-linking/l5/results.csv)
retain the actual host failure and KVM outcomes; this is not a general alias or
ownership proof.

## Notice it early

Inject failures at several migration offsets and test both state bytes and old dispatch after abort.

## Related lessons

[switching rollback state](switching-rollback-state.md), [px1 btf migration quiescence](px1-btf-migration-quiescence.md).
