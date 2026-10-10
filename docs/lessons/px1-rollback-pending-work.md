# Intact state and code did not restore pending work on abort

The native KVM [rearming-work-rollback prototype](../../experiments/proto/rearming-work-rollback/README.md)
disabled a self-rearming work item, let its executing callback finish one
logical step, and injected migration failure in unpublished candidate storage.
Keeping every post-drain old byte and the old entry binding, then merely
enabling the item, left 63 steps unfinished. Nine aborts that also queued
one resumption completed all 64 steps exactly once, across three field-write
failure positions. Evidence:
`results/px1-rearming-rollback-20261010a/console.log.gz`.

## Cause and trade-off

Disabling the work item rejected its running callback's tail enqueue. The
old state therefore retained completed progress but no queued successor.
Enabling permits new enqueues; it does not recreate the rejected one. An
abort has to restore that pending progress as well as preserve state and
dispatch. This test knows there is exactly one suppressed successor and no
other producer, so it resumes once from the retained next-step field. That
knowledge does not generalize to multiple or coalesced arrivals without
accounting for their source semantics.

A separate negative control restored an early snapshot and resumed. It
recorded one duplicated effect despite a final counter of 64, illustrating
the existing [stale snapshot lesson](switching-rollback-state.md) in actual
native callback execution. The final counter alone missed the duplicate;
the separate effect record caught it. These are bounded native observations,
not a compiled switching proof or a demonstration of external I/O recovery.

## Existing rule

[Design Safety](../design.md) owns rollback and effect-ledger reversal.
The [rearming work diagnostic](px1-work-flush-generations.md) established
enqueue suppression during drain; this result adds the obligation to restore
pending progress on abort. No product code or admission rule was added.
