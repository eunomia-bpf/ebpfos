# An RCU-unlinked node was still a reader's traversal state

Removing an intrusive node from the published chain does not make its fields
exclusively reconstructible. An old RCU reader may still use its forward link
while its backward field already contains poison.

## What happened

The [2026-10-11 native phase prototype](../../experiments/proto/archive/typed-memory/rcu-unlinked-node-phases/analysis.md),
raw `results/proto-rcu-unlinked-node-phases-20261011/`, runs 64 cases in a
four-vCPU KVM guest. A reader on CPU 0 retains the middle node under RCU;
the sole updater on CPU 2 deletes or replaces it using the real Linux list
and hlist helpers. All 32 retained-link cases preserve the old reader's tail
while fresh readers observe the new topology. All 32 premature `INIT_*`
controls change that tail: old list traversal sees self-links and old hlist
traversal ends at NULL. Every object remains allocated; poison is never followed.

The old backward field is poison in all retained-link cases despite the
readable forward link. No callback has completed at the held-reader snapshots;
all 64 actual `call_rcu` callbacks later finish after release is requested.
Reconstruction after callback and reader join yields the expected self/NULL
links. The adjacent CSVs retain all outcomes. This tests bounded native reader
and updater orderings, not BPF admission or a universal lifetime proof.

## Root cause

A phase model based only on published membership would classify the removed
node as inactive or fresh too early. RCU intentionally preserves the old
reader's path. Node lifecycle and individual field availability differ:
forward readability can coexist with an invalid poisoned backward field.

## Options and trade-offs

Resetting immediately is simple and produces the expected current-head shape,
but changes the old reader's observations. Preserving the original links until
reader retirement requires retained lifetime and a checked phase transition;
it matches the tested Linux paths without copying nodes or adding source
guards. A stronger non-null annotation cannot certify poison as a live pointer.
The prototype measures no performance benefit or implementation of that model.

## Decision and rule location

[The approved memory model](../history/idioms/memory-model.md) owns checked construction,
mutation and publication facts; U owns its implementation. This finding adds a
source constraint, not a new verifier exception, budget or unchecked annotation.
[Design P3/P4/P5](../../docs/design.md) requires preserving source memory, reader lifetime
and replacement behavior.

## Notice it early

Hold a real reader at the node across deletion/replacement, and compare both
the old path and the newly published chain. Observe forward and backward fields
separately. Before reconstructing an unlinked node, identify who establishes
that no old reader can still use it; queue absence alone supplies no such fact.

## Related lessons

[Typed memory-model obligations](typed-memory-model.md),
[detached membership](detached-wait-membership.md),
[live continuation resources](continuation-live-resource-transport.md).
