# An unchanged work callback can overlap after its queue changes

The previous callback-identity prototype kept the queue fixed. Keeping only
the callback fixed is also insufficient: Linux's documented non-reentrance
conditions require the item to remain on the same workqueue.

In [this native KVM prototype](../../experiments/proto/workqueue-identity/README.md),
the same initialized work item and unchanged callback moved from a normal
unbound queue to a high-priority unbound queue while its first body slept on a
closed gate. In all six migration cases the successor ran on a different
worker, nice -20 versus the old worker's 0, with both bodies active. After the
successor finished, synchronous item cancellation returned false in
0.43–0.85 us while the old body remained held. Advisory busy reporting was zero.
Six same-queue controls serialized; six drain-before-move controls prevented
overlap. Every object's before/after tag was retained across all 36 entries.

The inspected Linux queueing path reroutes to an old executing worker's pool
only when its captured workqueue matches the newly requested queue. Collision
and item-flush lookups search the pool represented by the item, not all pools.
Moving the item can therefore hide old execution from item cancellation even
without changing its callback. Each worker still accounts completion to its
own captured queue. Keep both queues/code/data alive and join their outstanding
work; an item's latest association is insufficient evidence of retirement.

Different queue names alone need not produce different pools: unbound queues
can share pools with matching attributes. This test forced distinct priorities.
It establishes the permitted overlap for that setup, not overlap for every
queue move or a kernel bug. The compiler must preserve intentional source
queue changes as well as same-queue serialization. No eBPF admission, actual
code reclamation or compiled runtime was tested.

[Analysis and retained raw path](../../experiments/proto/workqueue-identity/analysis.md)
and [18-row key-data CSV](../../experiments/proto/workqueue-identity/measurements.csv)
provide the measurements. The lesson index is maintained by lane LS.
