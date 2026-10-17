# Analysis of an unchanged work callback moved between queues

Raw: [`results/px1-workqueue-identity-20261010a/`](../../../../../results/px1-workqueue-identity-20261010a).
The adjacent [measurements.csv](measurements.csv) contains every case:
18 rows, 35 columns, 2,930 bytes, extracted from unchanged `console.log.gz`.
This analysis and CSV are the committed record for that run. `commands.json`
records the build and KVM invocation; successful silent Kbuild emitted an empty
`build.log.gz`. Host tool versions are in `compiler-qemu.txt.gz`; derived
ranges are in `statistics.json.gz`. Raw remains compressed and untracked;
none was deleted.

## Execution and setup

The existing small-probe runner built this native diagnostic module and
loaded/unloaded it in real KVM: `-enable-kvm -cpu host`, four vCPUs, 512 MB.
It read the existing image directly. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC, built
Sat Oct 3 23:25:12 UTC 2026 with GCC 13.3.0
(`13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. The module compiler was that GCC;
QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). This is native Linux execution
only: no eBPF compilation, stock verifier admission or compiled runtime was
executed.

Each case initializes one ordinary `work_struct` once, with the same `body`
callback throughout. The first body records its worker PID, nice value and tag
`0xbcde0000 + index`, signals entry, and sleeps on an explicit release
completion. An unrelated witness on the intended destination must finish on
another worker while old activity remains one. Both unbound queues permit
four active items. The controller submits one successor using the same item
and callback; no work reinitialization, callback rebinding or data migration
occurs. Three policies run six times each:

1. **Same queue (CSV policy 0):** source and destination are the same normal
   unbound queue. Observe successor entry for a nominal 30 ms while the old
   gate stays closed, then release and join.
2. **Different queue/pool (policy 1):** destination is a separate queue with
   `WQ_UNBOUND | WQ_HIGHPRI`. Wait for successor entry and body completion
   while the old gate stays closed, then call `cancel_work_sync` and sample
   actual activity and advisory busy reporting. Only then release the old
   body and flush both queues.
3. **Drain before migration (policy 2):** with the item still associated with
   its source, call `cancel_work_sync`. A referenced separate kthread waits
   for a request, sleeps 10 ms and releases the old gate. After cancellation
   returns, submit the successor to the high-priority destination.

Different queue names alone would not establish different worker pools:
unbound queues with matching attributes can share them. High-priority versus
normal queues select different nice attributes; the inspected pool-sharing
comparison includes nice. Measured worker nice values are 0 versus -20.
No private pool identifier or internal field is accessed by the probe.
Policy 1 deliberately breaks the documented same-queue non-reentrance
condition; this is a controlled use outside that guarantee, not a kernel bug.

The destination's completion marker precedes its last callback instructions.
Early cancellation may therefore join a destination callback tail or find
that destination already finished. The probe never treats that marker or a
busy flag as full quiescence. Both queues and all callback code/state stay
allocated until final queue-wide flushes, item cancellation and destruction.
Error cleanup also releases gates and flushes both queues. The release kthread
has a held task reference through `kthread_stop_put`.

## Measured result

| Policy | Cases | Successor entered while old gate closed | Peak body activity | Worker nice, old/new | Early cancellation left old active |
|---|---:|---:|---:|---|---|
| Same queue | 6 | 0 | 1 | 0 / 0 | Not attempted |
| Move to high-priority queue | 6 | 6 | 2 | 0 / -20 | 6 |
| Drain, then move | 6 | Old already drained | 1 | 0 / -20 | Not attempted |

All initial busy samples were running (`2`). In policy 0, immediately after
successor enqueue the item reported pending plus running (`3`). No successor
entered during the 30.348–31.950 ms held observation. After release, both bodies
ran on PID 40; the successor entered 0.630–2.100 us after the old body's
recorded end. The unrelated witness ran on PID 12 while PID 40 slept, so lack
of successor progress was not lack of another runnable worker.

In policy 1, old PID 40 remained held while the successor ran on PIDs
74, 76, 79, 81, 83 or 85. Every successor observed another active body at entry.
The immediately-after-enqueue busy sample was pending (`1`), despite old
activity one: the item's destination pool no longer represented that old
execution. After destination-body completion, `cancel_work_sync` returned false
in all six cases; old activity remained one, and `work_busy` was zero.
This actual closed-gate observation establishes missed old execution
independently of the explicitly advisory busy flag. Successor entry preceded
the held old body's recorded end by 52.950–93.680 us.

In policy 2, cancellation returned false in all six cases but waited for the
running old body. Old activity was zero before successor enqueue. The new
worker had nice -20 and saw no other active body. Its entry was
93.390–155.000 us after the old body's recorded end, including completion of
the drain and subsequent publication.

All 18 successor enqueues returned true. All witnesses had PIDs distinct from
the old PID and observed activity one. All 36 entries retained their tags
before/after; final counts were two entries, zero active bodies and zero
pending work per case. The guest recorded `PX1_RESULT cases=18 status=pass`
and `PX1_EXIT=0`, with no WARNING, Oops or kernel BUG. All rows were intact;
no parsing repair was needed. The out-of-tree module taint is retained in raw.
The guest selected kvm-clock; no clocksource instability or watchdog timeout
was reported in this run.

## Timings and interpretation

| Policy | Successor queue call, us | Early item cancellation, us | Drain before move, ms | Final release through queue flushes, us |
|---|---|---|---|---|
| Same queue | 11.020–16.620 | Not attempted | Not attempted | 78.430–169.220 |
| Different queue/pool | 11.360–17.640 | 0.430–0.850 | Not attempted | 35.150–89.210 |
| Drain before move | 14.700–27.100 | Not attempted | 10.304–12.884 | 46.800–93.410 |

The drain interval includes an imposed 10 ms sleep and scheduling, not an
intrinsic switch cost. Its slowest case, index 13 at 12.883780 ms, is retained.
The final phases differ: policy 1 already finished its destination body,
policy 0 still needs its serialized successor, and policy 2 already drained
its source. Their times are not interchangeable switch-latency measurements.
All intervals include clock and scheduling overhead; no ordinary-call cost,
latency bound or general workload performance conclusion is claimed.

CSV booleans/counters are integers. `policy` maps to the numbered setups above
minus one. Unperformed result/activity samples use -1; unperformed timed
phases use zero. `held_entries` and `held_active` are sampled just before the
final release/flush phase. They describe an old-held state only in policies
0/1; in policy 2 the old body is already drained and the successor may or may
not yet have entered. `new_vs_old_finish_ns` is signed and compares body entry
to the old body's instrumented end, before all callback tail instructions
return. Actual overlap follows from successor entry while the first gate
remains closed; final queue flushes supply the full joins.

## Mechanism and lesson

The [Linux non-reentrance documentation](../../../../../kernel/Documentation/core-api/workqueue.rst)
requires unchanged callback, unchanged item initialization and no move to
another workqueue. In the inspected
[workqueue source](../../../../../kernel/kernel/workqueue.c), `__queue_work` examines
the prior pool. It routes back to an executing worker's pool only if that
worker's captured workqueue matches the requested workqueue. Migration to a
different queue therefore permits placement in another pool. Collision lookup
matches work address and function inside the selected pool, not across all
pools. Unchanged callback identity cannot find an execution in another pool.

`start_flush_work` obtains the pool represented by the work item's current
state and searches that pool. `cancel_work_sync` uses the synchronous item-flush
path after obtaining pending ownership. Once the item points to the newer pool,
that path can find a newer execution, or none after it finishes, while an older
source-pool execution remains live. Workers retain their own captured
`current_pwq`; completion/accounting still belongs to the queue that dispatched
each body. Flushing both known queues after releasing the old gate joins both
before destruction. We did not separately hold the destination body during
cancellation, so this run establishes that cancellation misses the old body;
which held destination body it waits for remains a follow-up measurement.

For compiler/runtime replacement, preserve the source's identity-sensitive
queue/callback relationships and retain every outstanding execution's queue
and code lifetime. Stabilizing only the callback does not establish retirement
if a runtime also moves the item. Source code intentionally moving work may
allow overlap; a compiler must preserve that behavior rather than promise
unconditional serialization. This bounded native test does not discover
registrations automatically, remove code mappings, prove arbitrary producers
safe, or implement an eBPF runtime.

The [extractor](extract.py) checks row fields/order, success markers, tags,
witness tasks, entry totals and final pending/active state. CSV size, compressed
streams, links and temporary build cleanup were checked. No canonical IR, BTF
or kernel image was copied; no product code changed and no whole-image batch ran.
