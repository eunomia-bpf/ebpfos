# Analysis of successors while an old work body sleeps

Raw run: [`results/px1-running-work-successor-20261010a/`](../../../../../results/px1-running-work-successor-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 36 cases,
38 columns and 5,767 bytes. This is the committed small key data for the run.
`console.log.gz` retains guest output; `commands.json` records the build and
KVM invocation. Successful silent Kbuild emitted an empty `build.log.gz`.
`compiler-qemu.txt.gz` records host versions and `statistics.json.gz` derived
summaries. Raw remains compressed and untracked; none was deleted.

## What ran

The shared small-probe runner built this native diagnostic module, then loaded
and unloaded it under real KVM: four vCPUs, 512 MB, `-enable-kvm -cpu host`.
It read the existing image directly. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built Sat Oct 3 23:25:12 UTC 2026 with GCC
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. The module compiler was GCC
13.3.0; QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). The guest selected
kvm-clock; no clocksource instability was reported in this run. The native
out-of-tree module taint is visible. No eBPF program was built, admitted or
executed; this supplies native API evidence only.

Each case allocates an unbound workqueue with maximum active items four,
initializes one delayed work item with native `old_body`, then queues it with
zero delay. The first body records tag `0x9abc0000 + index`, worker PID and
entry clock, signals entry and waits on a completion. Its callback function,
work item and destination queue are unchanged throughout the case. Unlike an
ordered queue, this queue permits another item to progress during the hold.

The controller inspects running-only work and calls `mod_delayed_work` with
zero or 50 ms delay. It optionally makes a second call with zero or 50 ms
delay. It then waits for any timer pending flag to clear, polling with
`msleep(1)` and a one-second timeout. This observes timer-stage completion
while the first work body remains held; a fixed delay is not used to infer
expiry. An unrelated work item is queued and must acknowledge completion before
the first body is released. It records the target's entries/active count and
its own PID, demonstrating actual execution on a different worker.

After inspecting the running-plus-pending state, the controller releases the
old body and waits for the successor's completion. It flushes the queue to join
worker returns, then synchronously cancels delayed work and destroys the queue.
The two bodies each record before/after tags and their own entry/body-end
timestamps. Neither self-requeues or changes bindings. All code and state stay
mapped until final cleanup, with no external producer or subsequent enqueue.

## Results

Six cases per policy; tick counts equal milliseconds in this guest:

| First requested delay | Second modification | First / second return | Timer pending after modifications | Bodies before release / final |
|---|---|---|---:|---:|
| 0 | None | false / absent | 0 each | 1 / 2 each |
| 0 | 0 | false / true | 0 each | 1 / 2 each |
| 0 | 50 ms | false / true | 1 each | 1 / 2 each |
| 50 ms | None | false / absent | 1 each | 1 / 2 each |
| 50 ms | 0 | false / true | 0 each | 1 / 2 each |
| 50 ms | 50 ms | false / true | 1 each | 1 / 2 each |

All initial work pending flags were zero and `work_busy` was `2` (running).
Thus the first false modification return did not describe absence of an old
call: it described the lack of a pending successor before creating one. Work
pending became one in every case. All 24 second calls returned true, updating
the already-pending successor; there were never three body entries.

After any timer expired, all 36 held observations had work pending one, timer
pending zero, busy flags `3` (running plus pending), entries one and active
count one. The unrelated work item also observed entries/active one. Its
worker PID was 12 in every case, distinct from the held worker PID 55. The
queue therefore continued to execute other work while this particular old
body blocked its successor.

All 36 successors later ran on PID 55, the same worker as their predecessors.
They started after the recorded first body's end timestamp; instrumented peak
activity was one. All 72 body entries retained the original before/after tag.
Final counts were two entries, zero active bodies and zero timer/work pending.
Final cancellation returned false because no pending instance remained after
the queue flush. The guest recorded `PX1_RESULT cases=36 status=pass` and
`PX1_EXIT=0`, with no WARNING, Oops or kernel BUG. No serial-row repair was
needed.

`policy` is `3 * first_nonzero + second`, where `second` is 0 for absent,
1 for zero delay and 2 for 50 ms. `first_delay` and `second_delay` are jiffies;
absent second modification has `second_rc=-1` and `second_ns=0`. Final timer
observations are taken before queue destruction. Worker PIDs establish distinct
tasks in this run, not CPU affinity or general worker identity persistence.

## Timing and scope

First zero-delay calls took 14.270–66.830 us; first 50 ms calls took
0.480–3.160 us. Second zero-delay calls took 0.440–72.430 us, depending on
whether they rescheduled queued work or advanced a timer. Second 50 ms calls
took 0.130–1.310 us. Clocks and native queue/timer bookkeeping are included;
these samples establish no comparative throughput or latency bound.

Where final delay was 50 ms, the timer-stage observation took
50.452–52.160 ms and the first body remained held for 50.858–53.793 ms
including polling and witness execution. Final zero-delay cases remained held
0.125–0.781 ms while modification, witness execution and inspection completed.
No timer stage was needed for those cases.

Release through successor completion and queue flush took 62.370–6,530.970 us.
Case 26 retained the 6,530.970 us outlier; no cause is assigned from this run.
The recorded successor entry followed its predecessor's body-end timestamp
by 0.420–2.920 us. That interval includes the predecessor's remaining tail
and worker dispatch; it is not the full queue-drain or retirement latency.
Body-end timestamps and active counters stop before the C function actually
returns, so they do not prove absence of overlap over every instruction.
The held-state observations directly establish that no successor entered while
the first body waited. Final flush/cancellation provide the actual joins.

## Cause and retirement implication

The inspected [Linux documentation](../../../../../kernel/Documentation/core-api/workqueue.rst)
guarantees non-reentrance only when the callback is unchanged, the item is not
reinitialized and submissions stay on the same queue. The inspected
[workqueue implementation](../../../../../kernel/kernel/workqueue.c) clears the
pending state for executing work; modification can claim that bit and schedule
a successor even while the old body remains active. Repeated modification
then changes that one pending successor instead of adding another.

`__queue_work` preserves the executing pool for the same queue. The worker's
collision check matches both the work address and callback function, then
defers a matching item to the worker already executing it. This source
mechanism explains the same-worker successors and continued unrelated-item
progress. Its documented conditional guarantee is separate from this bounded
measurement; the counters alone are not a general concurrency proof.

For component retirement, a running old call and a queued old successor are
distinct holders. Updating a delay did not replace, restart or release the
entered body, and waiting only for that body would omit the successor. The
runtime must preserve the source's one-item scheduling/coalescing semantics
and retire both holders. Two modification calls are not automatically two
distinct source requests requiring two future executions.

This experiment does not change `work.func`, reinitialize the item, move it
to another queue, physically unload old code, generate BTF migration, preserve
requests across rollback, test PREEMPT_RT or discover registrations. No
switching proof or generic reference-clearance claim follows. The old callback
address remains in its own initialized container until module unload.

[extract.py](extract.py) reads the unchanged compressed console, verifies exact
fields/order, retained tags, distinct witness PID, entry/peak counts, final
pending/active state and terminal completion, then writes LF CSV. CSV size,
links, compressed streams and temporary module/initramfs cleanup were checked.
No canonical IR/BTF/image was copied, no whole-image batch ran and no product
code changed.
