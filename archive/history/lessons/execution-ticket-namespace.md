# Local execution counters collided across caller records

## What happened

The [allocator runtime counterexample](../../archive/experiments/rt-component-runtime/slot-tokens-analysis.md)
executes two actual old source calls retaining CPU-local pointers in separate
native and compiled KVM guests. Both slots issue ticket `1`. Swapping their
completion tickets clears both records; a complete closed inventory then
reports zero blockers while both source calls still execute. Raw
`results/rt-slot-tokens-unsafe-20261013-02/` and the adjacent counterexample CSV
retain the false zero. No migration, publication or retirement follows it.

## Cause and repair

Each slot's increment distinguished reuse of that slot, but two local counters
could produce the same value. Atomic exclusion serialized both operations
without giving them distinct identities. Source completion delivered to the
wrong record could therefore pass the ticket check.

The compiled runtime now reserves the positive odd ticket from the shared
inventory writer's sequence. Each writer interval advances that sequence, so
reservations in different slots of the same inventory differ. Occupied,
overflowed and stale slot states refuse. Bound input claims and execution
reservations share this ticket; their public layouts and signatures stay fixed.
No extra kernel operation or verifier change is needed.

The repaired pair, `results/rt-slot-tokens-20261013-01/`, rejects all sixteen
wrong-slot completions, preserves both actual held records and finishes 168
inputs/336 original calls. The fresh actual-manager replacement regression
also passes. The first missing-library host build is separate from execution.

## Limits and rule location

Tickets belong to an inventory with stable slot membership and lifetime;
different inventories remain separate namespaces. Resetting a live inventory
or exchanging its slots violates that ownership. Old local-counter reservations
must finish before adopting the new protocol; they cannot be renumbered while
callers retain their old tickets. This is integrity for retained completion
requests, not an unforgeable capability or general frame-discovery proof.

[Design Safety](../../../docs/design.md#safety) and the [frozen switching obligations](../idioms/component-switching.md)
own whole-call quiescence and retirement. Test stale requests against different
simultaneously live records, not only reuse of one record. Preserve actual
execution/holder observations rather than treating an empty supplied inventory
as sufficient evidence that all source calls finished.
