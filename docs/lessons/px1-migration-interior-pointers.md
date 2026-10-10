# Retaining field values does not retain pointers into relocated objects

The recorded failure or scope limit shows why retaining field values does not retain pointers into relocated objects.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

Scalar migration left 100,000 aliases updating the old storage. BTF-offset
translation of explicitly registered aliases redirected every update to the
new objects; its planning cost was 1.77 ms versus 4.06 ms scalar copying.
Evidence: `results/px1-interior-pointers-20261010a/console.log.gz`.

Aliases to removed or widened fields required rejection; failed preflight
kept every published alias intact. BTF supplied offsets, not the closed
alias registry. `docs/design.md` Components/data/versions and Safety own
migration correctness; field-value equality alone does not establish its
abstract-state or pointer-preservation obligation.

## Root cause

Scalar field copying left aliases referring to the old allocation.

## Options and trade-offs

Keeping objects in place avoids pointer rebasing but constrains layout changes. Registered alias translation enables a supported relocation with planning cost and more metadata effort; it cannot infer all escaped pointers. Unknown/removed selectors must refuse. P4/P5 requires complete holders and abstract-state preservation, beyond native private-object tests.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

After migration, update through every registered alias and observe which allocation changed.

## Related lessons

[stale pointee layouts](stale-pointee-layouts.md), [source census authority](source-census-authority.md).
