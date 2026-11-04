# Bounded WK cache collection

Raw: `results/wk-cache-gc-20261013/` on the PVC; [key CSV](wk-cache-gc-20261013.csv).

The live code collector reduces inventoried cache allocation from
**490.97 GB to 189.99 GB**, removing 557,428 unreferenced blobs and reclaiming
300,978,540,544 allocated bytes. Independent `du` reads **192.11 GB**, including
directory allocations and concurrent writes, below the **200 GB** bound.
Root free space rises from **57.16 GB to 355.65 GB**; the required 150 GB
reserve passes. These are independent filesystem readings, not an assertion
that other writers stopped.

All **55,587 blob symlink references** under `results/` and `.build/` are
protected. New cache readers/writers claim blobs in locked append-only active
journals; collection synchronizes those claims before unlinking. The frozen
active controller keeps its saved manifest, newer receipt references and
record-access activity protected without restart. Oldest unprotected access
times are selected first. Records whose output or unit blobs disappear return
normal misses: ten actual removed-output records return both ordinary and
packed misses, with zero errors. Eighty final host controls also exercise
concurrent readers, both symlink trees, LRU ordering, producer re-execution
and retained evidence surviving scratch loss. They are host diagnostics,
not KVM or admission claims.

`Cache.prune()` runs bounded collection after each batch. A live cache watcher
also catches the frozen controller's completion and checks every fifteen
minutes, using a 190 GB target to leave headroom below the 200 GB bound.
It holds a shared lease so the frozen controller's obsolete collector cannot
delete linked inputs at its boundary. Protected inputs are never evicted;
an impossible bound is reported. Published retained compressed evidence is
materialized on the PVC, while temporary build inputs may use cache links.
Analysis and this CSV are committed on the PVC. Raw here retires only after
both are pushed.

Initial host controls caught a record-only cache lacking a blob directory,
a new shard publishing before its watch was installed, and directory-read
events recursively re-enumerating themselves until the activity queue
overflowed. Those attempts ran before real-cache deletion. The corrected
watch scans only directory creation/rename events and retains pre-watch
receipts. `initial-control-diagnostics.json.gz` records these failures.

The first live collection finished in 307.08 seconds. Final controls include
subsequent scan/monitoring refinements; they do not change the measured
eviction policy. The sole whole-image controller, frozen compiler and
eleven-import verifier image remain unchanged. Whole-image admission and
BusyBox closure deltas are still pending.
