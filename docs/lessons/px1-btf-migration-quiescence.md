# BTF layout information does not supply live-object ownership

A BTF-derived name/offset/integer-width migration retained all four fields
of 100,000 objects (including signed widening) in native KVM, with no bad
objects. Copying took 4.08 ms; waiting for the access lock took 45.05 ms.
Evidence: `results/px1-btf-migration-20261010a/console.log.gz`.

The prototype supplied an object registry, shadow storage, zero defaults
and exclusive publication. BTF supplied none of their ownership or semantic
conditions, and relocated objects do not establish preservation of interior
pointers. `docs/design.md` (Components, data and versions; Safety) owns the
end-state migration requirements. This measures one supported layout case.
