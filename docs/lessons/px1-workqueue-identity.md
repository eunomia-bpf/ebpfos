# An unchanged work callback can overlap after its queue changes

The previous callback-identity prototype kept the queue fixed. Keeping only
the callback fixed is also insufficient: Linux's documented non-reentrance
conditions require the item to remain on the same workqueue.

## What happened

On 2026-10-10 [fc2ef6cc](https://github.com/eunomia-bpf/ebpfos/commit/fc2ef6cc) published [this native KVM prototype](../../experiments/proto/archive/runtime/workqueue-identity/README.md),
the same initialized work item and unchanged callback moved from a normal
unbound queue to a high-priority unbound queue while its first body slept on a
closed gate. In all six migration cases the successor ran on a different
worker, nice -20 versus the old worker's 0, with both bodies active. After the
successor finished, synchronous item cancellation returned false in
0.43–0.85 us while the old body remained held. Advisory busy reporting was zero.
Six same-queue controls serialized; six drain-before-move controls prevented
overlap. Every object's before/after tag was retained across all 36 entries.

The [analysis](../../experiments/proto/archive/runtime/workqueue-identity/analysis.md) records four-vCPU/512-MB KVM, native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 and QEMU 8.2.2. Raw: `results/px1-workqueue-identity-20261010a/`; the adjacent [18-row CSV](../../experiments/proto/archive/runtime/workqueue-identity/measurements.csv) retains all cases. No compiled eBPF was attempted.

## Root cause

The inspected Linux queueing path reroutes to an old executing worker's pool
only when its captured workqueue matches the newly requested queue. Collision
and item-flush lookups search the pool represented by the item, not all pools.
Moving the item can therefore hide old execution from item cancellation even
without changing its callback. Each worker still accounts completion to its
own captured queue. Keep both queues/code/data alive and join their outstanding
work; an item's latest association is insufficient evidence of retirement.

## Options and trade-offs

Keeping the original queue and callback serialized this control and avoids migration work, but cannot replace source code that intentionally changes queues. Drain-before-move preserved sequential execution here and delayed publication by 10.304–12.884 ms including an imposed 10 ms release hold. Tracking each outstanding queue/version permits intentional source overlap but adds lifetime-accounting effort. Final flushing of both known queues supplied full joins; no general registration census or reclamation protocol was implemented. Runtime dispatch/queue overhead and compiled stock acceptance remain unmeasured. Preserve Linux's conditional scheduling semantics under [Design P4/P5/P6](../design.md); an unconditional serialization rule would change them.

## Decision and rule location

[Design Safety](../design.md) requires retired code's executions to finish, while source queue changes remain source operations. The native experiment adds a counterexample to callback-only lifetime accounting and no product route. Its [source contract](../../kernel/Documentation/core-api/workqueue.rst) gives the same-queue non-reentrance condition.

## Notice it early

Different queue names alone need not produce different pools: unbound queues
can share pools with matching attributes. This test forced distinct priorities.
It establishes the permitted overlap for that setup, not overlap for every
queue move or a kernel bug. The compiler must preserve intentional source
queue changes as well as same-queue serialization. No eBPF admission, actual
code reclamation or compiled runtime was tested.

Keep the old gate closed while checking successor entry and a witness worker. Record priority/pool distinctions and each worker's original queue; drain all known queues before cleanup. Body timestamps stop before callback tails, so they are not full-return evidence.

## Related lessons

[Callback identity](px1-work-callback-identity.md), [item join scope](px1-workqueue-join-scope.md), [running successors](px1-running-work-pending-successor.md), [flush generations](px1-work-flush-generations.md).
