# Analysis of callback rebinding during entered work

Raw: [`results/px1-work-callback-identity-20261010a/`](../../../../../results/px1-work-callback-identity-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 18 cases,
37 columns and 2,958 bytes, extracted from the unchanged `console.log.gz`.
This analysis and CSV are the committed data record for the run.
`commands.json` records the actual build/KVM invocation; successful silent
Kbuild emitted an empty `build.log.gz`. Host versions are recorded in
`compiler-qemu.txt.gz` and derived summaries in `statistics.json.gz`.
Raw remains compressed and untracked; none was deleted.

## Execution and setup

The small-probe runner built this native diagnostic module and loaded/unloaded
it in real KVM, four vCPUs, 512 MB, `-enable-kvm -cpu host`, reading the
existing image directly. The guest was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built Sat Oct 3 23:25:12 UTC 2026 with GCC
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. The module compiler was GCC
13.3.0; QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). No eBPF program was
compiled, admitted or executed. This is native API diagnostic evidence only.

Each case creates an unbound workqueue allowing four active items, one delayed
work item submitted with zero delay, and an unrelated witness item. The old
body records version 1, tag `0xabcd0000 + index` and worker PID, then signals
entry and waits on a completion. The witness must execute on a different
worker while the old body is still active, establishing queue progress.
The new body records version 2 and the same tag. Body counters and clocks
cover their instrumented regions; all code/state stay mapped until final joins.

The three policies, six cases each, are:

1. Directly store `new_entry` into the work's callback while the old callback
   is held, then submit the same item with zero delay. Require the new body
   to enter and finish before releasing the old one. Call synchronous item
   cancellation while the old body remains held and inspect actual activity.
2. Keep `work.func` equal to `stable_entry`, whose single entry-time pointer
   load chooses `old_entry` or `new_entry` for the entire body. Rebind that
   separate inner entry and submit the successor. Observe it for a nominal
   30 ms while the old body remains held, then release and join.
3. Before changing `work.func`, synchronously cancel/drain the old item with
   its callback unchanged. A separate kthread sleeps 10 ms after a release
   request and opens the old gate. Only after cancellation returns does the
   controller bind and submit the new callback.

Policy 0 intentionally violates the documented unchanged-function condition;
it does not demonstrate a kernel failure within that condition. The aligned
pointer store uses `WRITE_ONCE`, and both valid same-signature callbacks remain
allocated. The experiment never frees code or state while either body runs.
The final queue-wide flush joins all outstanding worker returns independently
of which callback is currently stored in the item; synchronous cancellation
and queue destruction follow. Error cleanup also releases the gate and flushes
before destroying storage.

## Observed results

| Policy | Cases | Busy after binding | Active old body before new enqueue | Peak instrumented activity | New body saw old active | Old/new versions |
|---|---:|---:|---:|---:|---:|---|
| Direct rebind while held | 6 | 0 each | 1 each | 2 each | 1 each | 1/1 and 2/2 |
| Stable entry snapshot | 6 | Running, 2 each | 1 each | 1 each | 0 each | 1/1 and 2/2 |
| Drain then rebind | 6 | 0 each | 0 each | 1 each | 0 each | 1/1 and 2/2 |

Every initial busy sample was running (`2`). After direct rebinding it became
zero even though the first body remained held. The new body ran on PID 12
while the old one remained on PID 40, and it observed another active body at
entry in every case. After that new body completed, synchronous cancellation
returned false in all six cases with the old body's active count still one.
The negative control therefore demonstrates actual missed old execution, not
just a possibly stale advisory busy result. It never treats that return as
permission to reclaim storage.

Stable-entry successors did not enter during the 30.554–31.784 ms observation.
After release they ran on the same worker PID 40, with peak activity one.
The old call retained its captured version 1 through its wait; the successor
captured version 2. Draining before direct rebinding returned false because no
instance was pending, but waited for the entered old body; active count was
zero before new enqueue. Its new body also ran on PID 40 in this run.

All 18 new enqueues succeeded. The unrelated witness ran on PID 12 or 61,
always distinct from the old worker, and observed old activity one. All
36 callback entries retained their before/after tags. Final counts were two
entries per case, zero active bodies and zero pending work/timers, after queue
flush and cancellation. The guest recorded `PX1_RESULT cases=18 status=pass`
and `PX1_EXIT=0`, with no WARNING, Oops or kernel BUG. All serial rows were
intact; no parser repair was needed.

CSV `policy` values 0/1/2 denote direct/stable/drain-first. Unperformed
operations use -1 for their result/activity fields and zero for their elapsed
times. `held_entries`/`held_active` are sampled after the selected policy's
observation, before the final release/flush. In drain-first cases the old body
was already released and the new body may or may not have entered at that
sample; those columns are not used as a held-state claim for that policy.

## Timings and limits

Binding stores took 30–190 ns including clock reads. The deliberately early
cancellation after direct rebinding took 0.710–1.130 us and left the old body
active. Correct drain before rebinding took 10.417–11.403 ms including the
controlled 10 ms release sleep and scheduling. Release through new-body
completion and queue flush took 58.870–1,336.480 us across the policies.
Their phases differ: in the direct case new code already finished, while
drain-first had already retired the old execution before this interval.
These intervals are not interchangeable switch-latency measurements.

`new_vs_old_finish_ns` is signed. In direct cases the new body entered
225.350–1,017.800 us before the held old body's recorded end. Stable-entry
successors entered 1.070–1.720 us after that end. Drain-first new bodies
entered 112.540–894.840 us afterward, including cancellation completion and
publication. These clocks and active counters stop before all tail instructions
return, so they alone do not prove global non-overlap. Direct overlap is
established by entry while the old completion gate remains closed. Final flushes
join full worker returns. Scheduling and clocks are included; no bound or
ordinary-call overhead comparison is claimed.

The guest selected kvm-clock and printed one clocksource watchdog remote-CPU
read timeout. The native out-of-tree module taint remains visible. Those facts
limit timing interpretation and are retained in raw output.

## Mechanism and lesson

The inspected [Linux workqueue source](../../../../../kernel/kernel/workqueue.c)
captures `worker->current_func` before invoking a callback.
`find_worker_executing_work` matches both the item address and current callback
function. This predicate is used by queue collision handling, `work_busy` and
the synchronous item's work-flush path. Direct rebinding changes the predicate
while the worker retains the old function, so the old body no longer matches.
It can permit another worker to execute the new function and prevent item
cancellation from finding the old body. Queue-wide flush still joins these
known outstanding instances before cleanup.

The [documented non-reentrance contract](../../../../../kernel/Documentation/core-api/workqueue.rst)
requires an unchanged function, no item reinitialization and the same queue.
Stable outer entry keeps this kernel-facing identity while snapshotting a
version once per call. Drain-first keeps the old identity until the old worker
has returned. Both are bounded native comparators, not new product runtime
mechanisms. Preserving identity for implementation replacement must also stay
distinct from a Linux source operation deliberately changing to a different
callback; forcing stable identity for every source update could change behavior.

The compiler/runtime must preserve identity-sensitive source relationships
alongside call-version and lifetime rules. Callback-address publication can
change ordinary scheduling and even which old execution a synchronization
operation finds. An advisory busy flag or a return after changed identity is
not a quiescence certificate. The experiment does not replace compiled eBPF,
physically reclaim code, migrate BTF layouts, discover registrations or prove
arbitrary producer/queue/context safety. Both versions remain mapped, and their
own containers still hold initialized callback pointers until module unload.

[extract.py](extract.py) checks fields/order, markers, tags, per-call version
markers, distinct witness tasks, entry counts and final pending/active state,
then writes LF CSV. CSV size, links, compressed streams and temporary build
cleanup were checked. No canonical IR/BTF/image was copied, no whole-image
batch ran and no product code changed.
