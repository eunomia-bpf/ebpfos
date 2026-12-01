# BTF layout information does not supply live-object ownership

The recorded failure or scope limit shows why bTF layout information does not supply live-object ownership.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

A BTF-derived name/offset/integer-width migration retained all four fields
of 100,000 objects (including signed widening) in native KVM, with no bad
objects. Copying took 4.08 ms; waiting for the access lock took 45.05 ms.
Evidence: `results/px1-btf-migration-20261010a/console.log.gz`.

The prototype supplied an object registry, shadow storage, zero defaults
and exclusive publication. BTF supplied none of their ownership or semantic
conditions, and relocated objects do not establish preservation of interior
pointers. `docs/design.md` (Components, data and versions; Safety) owns the
end-state migration requirements. This measures one supported layout case.

## Root cause

Inference: offsets and widths describe a transform but supply neither stable source memory nor a complete live-object registry.

## Options and trade-offs

BTF-generated copying reduces hand-written migration effort but cannot infer semantic field identity or ownership. Supplied registries/shadow storage make a useful native prototype, with memory and drain cost. Compiled migration and complete holders remain needed under P4/P5; this result is not stock eBPF admission.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Separate copy time from lock wait and enumerate aliases before publishing new storage.

## Related lessons

[stale pointee layouts](stale-pointee-layouts.md), [px1 migration interior pointers](px1-migration-interior-pointers.md).

The [V entry-link epoch and CSVs](../../experiments/v-linking/owned-epoch-20261028/analysis.md) execute BTF-generated widening and current-value inverse through BPF_LINK_UPDATE over 256 private scalar objects. All twelve 4-KiB snapshots decode exactly and the separate native oracle agrees, but the population and task-only ownership come from the supplied native fixture, not from BTF. Nine native program objects remain staged; no general owned-type, pointer/reference or dynamic-population admission follows. The kernel checks stopped frames and publishes state/text together; a partial write and an out-of-range inverse both preserve the prior state.
