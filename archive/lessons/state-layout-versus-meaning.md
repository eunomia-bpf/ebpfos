# Copying matching fields did not preserve their state meaning

A structural migration can preserve every field's bytes while the replacement interprets those fields differently. Layout compatibility and successful stock loading therefore do not establish preservation of the object's abstract state.

## What happened

[d84acaab](https://github.com/eunomia-bpf/ebpfos/commit/d84acaab), committed 2026-10-02, added the [kfifo semantic-collision control](../history/toolchain-before-end-state/kfifo-lifecycle/README.md). Its retained raw directory is named `results/kfifo-lifecycle-persistent16migratesemantic-20261003/`; the commit date and artifact's name should not be silently equated. The replacement kept the successful layout's names, widths and offsets but exchanged the meaning of `in` and `out`. A seven-field copy plan still generated, both programs loaded in KVM, and copied counters/data were present. The replacement returned `-3` at its occupancy invariant before completing the read. The record also requires explicit semantic correspondences for renamed counters; DWARF did not infer them.

## Root cause

Inference from the negative control: the migration planner established structural field correspondence, while abstract-state equivalence depended on how code used those fields. Name and representation equality omitted that relationship.

## Options and trade-offs

Byte or same-name field copies are cheap and preserve representation only. Explicit rename/default mappings express intended correspondences but still need a semantic argument. Differential controls catch particular wrong interpretations; they cannot prove all traces or concurrency. A verified migration generator can prove retained-field preservation, while component contracts and refinement establish abstract-state preservation. That separation takes more effort but fits [Design Safety and What is proven](../../docs/design.md). It adds replacement-time work, not a necessary per-call copy, and leaves stock admission unchanged.

## Decision and rule location

[Design Safety](../../docs/design.md) requires equality of abstract state across migration; What is proven distinguishes the generator theorem from implementation equivalence. The historical flat-state control found the defect; general safe migration and replacement remain open in [the implementation plan](../../docs/implementation.md).

## Notice it early

Use an equal-layout replacement that deliberately changes field meaning, retain pending data across the switch, and observe subsequent operations. A successful copy and load are insufficient observations.

## Related lessons

[Stale pointee layouts](stale-pointee-layouts.md), [switching proof scope](switching-proof-scope.md), [rollback pending work](px1-rollback-pending-work.md).
