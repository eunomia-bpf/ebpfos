# Analysis of joins with two held executions of one work item

Raw: [`results/px1-workqueue-join-scope-20261010a/`](../../../../../results/px1-workqueue-join-scope-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 18 cases,
35 columns and 3,308 bytes, extracted from unchanged `console.log.gz`.
This analysis and CSV are the committed record for that run. `commands.json`
records the actual build and KVM invocation. Successful silent Kbuild emitted
an empty `build.log.gz`. Host versions are in `compiler-qemu.txt.gz`, derived
ranges in `statistics.json.gz`, and the runner's case summary in
`summary.txt.gz`. Raw remains compressed and untracked; none was deleted.

## Execution and setup

The small-probe runner built and loaded/unloaded this native module in real
KVM using four vCPUs, 512 MB, `-enable-kvm -cpu host` and the existing image
read in place. Guest identity was Linux `7.1.8-00269-gb809cfaaf37b-dirty`,
#63 SMP PREEMPT_DYNAMIC, built Sat Oct 3 23:25:12 UTC 2026 with GCC 13.3.0
(`13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. The module compiler was that GCC;
QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). This is native Linux execution,
with no eBPF compilation, verifier admission or compiled runtime tested.

Each case initializes one ordinary work item and its callback once. Queue
its first execution on a normal unbound queue, wait for entry, then queue its
second on a separate `WQ_UNBOUND | WQ_HIGHPRI` queue and wait for that entry.
Each queue permits four active items. Independent completion gates keep both
bodies held. The same callback records ordinal, worker PID/nice and object tag
`0xcdef0000 + index` before waiting and after release. Different priority
attributes force different worker pools; different queue names alone need not.
Both enqueues complete before any synchronization operation starts, and there
are no further enqueues in the case.

A separate referenced kthread records its start time, signals an API-start
completion, then performs one operation, six cases per policy:

1. CSV policy 0: `cancel_work_sync(&item)`.
2. Policy 1: `flush_workqueue(destination)`.
3. Policy 2: `flush_workqueue(source)`.

The controller observes API completion for a nominal 30 ms with both gates
closed, then releases only the destination gate and waits for its body-done
marker. For policies 0/1, require API return while the source gate stays closed.
For policy 2, observe another nominal 30 ms without return, then release the
source and require return. In every case, additionally flush the destination
queue, record remaining activity, release source if still held, and flush both
queues before destroying them. Kthread references survive until
`kthread_stop_put`. Error cleanup releases both gates and joins all work too.

The API-start marker precedes invocation; an observation timeout alone is not
a scheduler trace proving the exact instant a thread entered an API. The
release order, actual return, activity samples and source-flush control jointly
establish the observed joins. The destination-body marker precedes callback
tail return, so a real destination flush follows it. No storage or code is
freed on the strength of a body marker, busy flag or early item cancellation.

## Observed results

| Operation | Cases | Returned while both bodies held | Returned after destination release with source held | Active bodies at return |
|---|---:|---:|---:|---:|
| Item cancellation | 6 | 0 | 6 | 1 |
| Destination queue flush | 6 | 0 | 6 | 1 |
| Source queue flush | 6 | 0 | 0 | 0, after source release |

All 18 cases began with two entries and two active bodies. Advisory
`work_busy` reported running (`2`), which is a bit, not an execution count.
Old bodies ran on PID 40, nice 0; destination bodies ran on distinct PIDs
73–125, nice -20. Peak instrumented body activity was two in every case.

None of the three operations returned during the initial
30.198–31.110 ms observation. After destination release, item cancellation
returned false in all six cases, with source activity still one and advisory
busy reporting zero. False describes prior pending status; it does not mean
that cancellation did not wait. The callback was already running when the
join began, and it stayed held throughout the first observation.

Destination flush also returned in all six cases with source activity one.
The extra destination flush after each returned cancellation/flush completed
in 0.500–3.170 us and still left source activity one in all 12 cases. Thus a
full destination-queue join, not merely a body-done marker, left the source
execution alive.

In the source-flush controls, completing destination did not release the join.
It remained without return during a further 30.339–30.966 ms observation, with
one active body and busy reporting zero. Only source release allowed return;
then actual activity was zero. Subsequent destination flush and final joins
also left zero active work.

All 36 callback entries retained their before/after tags. Each case ended
with two entries, zero activity and no pending work after both queue flushes
and final cancellation. The guest recorded `PX1_RESULT cases=18 status=pass`
and `PX1_EXIT=0`, with no WARNING, Oops or kernel BUG. All rows were intact;
no parser repair was needed. Out-of-tree module taint remains in raw.

## Timings and data interpretation

| Operation | API interval including imposed holds, ms | Destination release to API return, us | Source release to API return, us |
|---|---|---|---|
| Item cancellation | 30.469–31.017 | 137.790–175.170 | Return occurred before source release |
| Destination queue flush | 30.354–31.454 | 124.020–241.300 | Return occurred before source release |
| Source queue flush | 61.476–62.743 | 30,997.940–31,839.960, including second observation | 164.110–513.350 |

The source-flush maximum after source release is case 13, 513.350 us; it is
retained. The controller's post-destination completion wait was
0.510–115.840 us for cancellation and 46.190–181.940 us for destination flush.
The 0.510 us case means the API already completed before that particular wait
started; destination-release-to-return still measured 151.590 us in that case.
For policies 0/1, final source release through both queue flushes took
47.570–230.490 us. For policy 2, the measured final flush phase took
0.920–1.500 us because the source was already joined.

CSV `api_ns` measures the selected operation plus instrumentation between
start/end clock reads. Its imposed 30 ms gates dominate; no ordinary-call
cost, switch-latency bound or general performance conclusion is claimed.
`api_rc` is cancellation's boolean for policy 0; it is -1 for void queue flush.
`post_new_returned` is one for policies 0/1 and zero for policy 2 during its
second observation. `api_vs_new_release_ns` and `api_vs_old_release_ns` are
signed differences of API-end and gate-release timestamps; negative old-release
values show return before source release in policies 0/1. These are gate
release times, not callback-return times. Body counters end before the last
callback instructions; final queue flushes join full returns.

The guest selected kvm-clock and printed a watchdog remote-CPU 2 read timeout
near case 14. That message remains in raw. Scheduling, clock reads and the
watchdog observation limit timing interpretation; no causal explanation for
individual timing variation is established.

## Mechanism, API wording and implications

The inspected [workqueue source](../../../../../kernel/kernel/workqueue.c)
`start_flush_work` searches the pool currently represented by the work item.
The synchronous cancellation path calls that item-flush operation after
obtaining pending ownership. With the item associated with the newer pool,
it can wait for the destination execution while the older source execution
remains outside its lookup. Each worker retains its own captured queue and
queue accounting, so source/destination queue flushes retain distinct scope.
This run tests destination still executing when cancellation starts, unlike
[the preceding prototype](../workqueue-identity/README.md), which started its
early cancellation after the destination body-done marker.

The `cancel_work_sync` API comment says it can handle requeueing or migration
and guarantees no pending/executing work on return without racing enqueues.
A broad reading of that comment would cover this experiment, but this run has
no racing enqueues and still leaves old execution alive. Separately, the
[non-reentrance conditions](../../../../../kernel/Documentation/core-api/workqueue.rst)
require staying on the same workqueue; this experiment deliberately breaks
that condition to create simultaneous executions in different pools. Report
both facts. The bounded result does not resolve whether that simultaneous
migration is supported by the cancellation contract or requires an upstream
correction/clarification; it must not be reported as successful global
quiescence merely because the API is synchronous.

For component retirement, outstanding execution belongs to the queue and
code version that dispatched it, even after the item's association moves.
Account for those executions separately before reclamation; preserving a
callback address alone or draining only the item's latest destination is
insufficient in this setup. This prototype preserves all code/storage and
does not implement a compiled runtime, automatic registration discovery,
physical code reclamation, BTF migration or arbitrary producer safety.

The [extractor](extract.py) validates markers, row fields/order, tags, distinct
workers, entry/activity totals and final state before writing LF CSV. CSV size,
links, compressed streams and temporary build cleanup were checked. No canonical
IR, BTF or image was copied, no product code changed and no whole-image batch ran.
