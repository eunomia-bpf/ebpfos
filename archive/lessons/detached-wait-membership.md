# A detached wait entry’s poisoned links were not membership evidence

An intrusive list entry removed with list_del can contain poison rather than self-links. Testing that detached entry with list_empty does not answer whether it remains on the queue.

## What happened

The 2026-10-10 [PX1 effect-removal lesson](px1-effect-removal-order.md) records the failed membership check in `results/px1-ledger-20261010a/`. The corrected native effect prototype inspected the queue while testing timer shutdown, work cancellation and wait removal; the later result is `results/px1-ledger-20261010c/console.log.gz`. This is reported native KVM diagnostic evidence, not a compiled switching protocol.

## Root cause

The list predicate was applied to a deleted node whose links were no longer a valid list head. The prototype report identifies poisoned links as the cause.

## Options and trade-offs

Checking the detached node is cheap but tests the wrong invariant. Traversing/checking the authoritative queue under its source synchronization costs inspection effort and preserves Linux list semantics. Reinitializing the node can be appropriate only under the actual lifecycle contract; doing it merely to make a test pass changes the observation. Stock pointer lifetime and runtime retirement remain separate P3/P5 obligations; no performance gain follows.

## Decision and rule location

[Design Safety effect ledger](../../docs/design.md) owns complete retirement. This check is a prototype oracle repair under [CONTRIBUTING.md](../../CONTRIBUTING.md), not new product policy.

## Notice it early

Include an already-deleted intrusive entry in membership controls. Observe the owning queue and actual registration lifecycle.

## Related lessons

[px1 effect removal order](px1-effect-removal-order.md), [allocation reference protocols](allocation-reference-protocols.md), [workload oracle boundaries](workload-oracle-boundaries.md).
