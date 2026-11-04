# Actual timer requeue distinguishes cancelling work from completing it

## Question and setup

The [preceding shutdown control](../../native-abi/rcu-work-timer-shutdown/README.md)
deliberately prevented timer expiry, isolating work-to-timer rearming.
This follow-up lets the timer really fire while the work sleeps and
compares two native drains after a second invocation has been queued.

The module owns one RCU head, one work item, one timer and a private wait
queue. A C++ client drives serialized ioctls. Each case queues one RCU
callback and calls `rcu_barrier`; that callback queues the first work
invocation. Work records context and retains its actual worker task, then
blocks on the private gate. The controller observes state 2, off CPU,
running-work bit 2 and one actual entry/function belonging to that worker.
The RCU producer is already drained before the timer is armed for
`jiffies+1`. Its real handler queues the same work, then returns.

There are 16 cases: cancel/flush × hold 3/20 ms × repeat 0–3. The observer
waits for the timer callback and a running-plus-pending work mask of 3,
holds, then calls `timer_shutdown_sync`. This closes further timer rearming
and waits for its actual handler to finish. Both queueing paths use
`schedule_work` on the same queue with the same function; the work is not
reinitialized while live.

A kernel thread now calls either `cancel_work_sync` or `flush_work` while
the first invocation still sleeps. The controller observes the drain task
uninterruptible/off CPU, completion false and the same work wait entry.
The cancel cases remove the pending bit and retain running bit 2; flush
cases retain mask 3. After another 3/20 ms hold, the client releases the
work gate, waits for the private `complete_all` notification and calls
`kthread_stop` to join the drain function. Explicit task references keep
the worker and drain task structures live for observations, including
after the drain function returns.

The first work invocation attempts `mod_timer` after gate release. A second
invocation, if executed, records its context and immediately attempts the
same rearm. Shutdown suppresses every attempt. End markers and a body-active
counter are written before C return; they are telemetry, not standalone
frame-completion barriers. The native drain APIs, closed known producers
and the drain-thread join supply the intended completion argument. The
client observes another 3/20 ms window before dropping references and
reusing storage. All module code remains resident, retained by the open
controller file until ordinary close and unload.

No callback is substituted, no kernel source or product path is changed,
and no function field is manually cleared. The private ioctl input is
static under the controller mutex. This is a focused native Linux control,
not an automatically generated effect ledger or component switch.

## What ran

Only `results/px1-timer-queued-work-drain-20261010a/` was created. The
unchanged [focused runner](../rcu-function-switch/run.py) builds with native
Kbuild and static C++17, then boots QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. It reads the canonical
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. The temporary
initrd contains only the small module/client and BusyBox. No canonical
IR, BTF or image was copied; no whole-image batch ran.

The actual image is **Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC**, built **Sat Oct 3 23:25:12 UTC 2026**, GCC Ubuntu
**13.3.0-6ubuntu2~24.04.1**, GNU ld **2.42**. Recorded host tools are
GCC/G++ 13.3.0, ld 2.42, QEMU **8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18)**. Build, runner and extraction succeed
on their first attempts. Both guest verdicts report 16 cases; the client
reports 16 RCU callbacks, 16 timer callbacks and 24 work invocations.
Module unload succeeds and the guest exits with `PX1_EXIT=0`.
No WARNING/Oops/kernel BUG or guest failure appears. No eBPF load,
admission, code retirement or compiled-runtime execution is exercised.

The guest switches to `kvm-clock` at 0.947325 s. It retains three notices
at 2.635100/2.637705/2.640204 s: inter-CPU TSC instability, actual CPU0/CPU2
cycle readings and TSC watchdog instability. BusyBox stack-depth messages
are informational. All notices remain; timings are bounded observations,
not latency guarantees or compiled-runtime cost estimates.

## Results

| Observation | Cancel, 8 cases | Flush, 8 cases |
|---|---:|---:|
| Actual timer accepts queueing while first work sleeps | 8 | 8 |
| Work mask before shutdown/drain | 3 | 3 |
| Work mask while drain waits for gate | 2 | 3 |
| First work still asleep after drain hold | 8 | 8 |
| Second work invocations executed | 0 | 8 |
| Total completed work invocations | 8 | 16 |
| Drain call returns true | 8 | 8 |
| Final busy work, pending timer, private wait entry | 0 | 0 |

Every root and timer queue operation returns true. The timer handler
observes softirq mask 256 and `in_task=0`; every executed work body observes
task context, preemption count zero and IRQs enabled. Before release,
every work snapshot retains one entry/function and task identity, calls=1,
returns=0, state 2 and off CPU. In the draining/held snapshots, the separate
drain task also sleeps and completion stays false.

After gate release, cancellation completes the already executing first
invocation and removes the queued successor. Flushing completes both.
The eight second invocations run on the same worker TID as their first
invocation in this run; that placement is not a universal contract. There
are zero body-overlap errors, and every second begin timestamp follows
the first end marker. The native
[non-reentrance conditions](../../../../../kernel/Documentation/core-api/workqueue.rst)
require the function to remain unchanged, no queueing to another workqueue
and no reinitialization while live. This setup meets those conditions.
The body counter and timestamps alone are not a machine-frame proof.

All 24 work rearm attempts return zero and leave the timer inactive after
shutdown. The timer has already expired when shutdown is called, so its
return is zero in every case; its function becomes NULL nonetheless. The
post-join and final-window snapshots have work-busy zero, timer-pending
zero, no private wait entry, and completed invocation counts unchanged.
The allocated work object still stores its original function in every
case. No pointer inventory or code-freeing proof is inferred.

## Source effects and completion boundaries

[flush_work](../../../../../kernel/kernel/workqueue.c) waits for the last
queueing instance. [cancel_work_sync](../../../../../kernel/kernel/workqueue.c)
cancels pending work and waits for execution to finish, conditional on no
racing enqueues. Both return true here, but for different source reasons:
flush waited, while cancel found pending work. Their Boolean results are
not interchangeable completion counters.

For this closed graph, both drains leave known registrations idle, but
they have different invocation histories. A runtime cannot substitute
cancellation for source-required completion merely because both remove
future reachability. Completed effects and queued operations must be
preserved or handed over according to the Linux source's actual lifecycle.
This extends the [effect-ledger lesson](../../../../../archive/lessons/effect-ledger-retirement.md);
no new product rule, verifier gate or budget change is introduced.

After `kthread_stop` returns, 13 drain-task snapshots read state 0 and
`on_cpu=1`; three read `(128,0)`. After the observation window, all 16
read `(128,0)`. The task references preserve these structures. Separate
field readings do not locate execution or form a frozen snapshot.
The drain function's API call and C return precede the native kthread's
exit path: [kthread source](../../../../../kernel/kernel/kthread.c) calls
`threadfn(data)` before `kthread_exit`, and its exit completion is attached
to `vfork_done`. The same early exit-mm notification boundary described in
the [join lesson](../../../../../archive/lessons/px1-user-thread-join-kernel-exit.md)
can precede final task switch-out. The sampled pairs do not imply that the
already returned drain function still runs. Nor is joining that function
a retirement barrier for every component used by subsequent kernel exit.

## Timings

Elapsed minimum / median / maximum in ns, eight samples per row:

| Interval | Cancel | Flush |
|---|---|---|
| RCU barrier | 5,355,110 / 16,965,105 / 23,304,200 | 5,261,690 / 13,180,655 / 24,636,170 |
| Timer arm start to handler begin | 2,729,250 / 2,896,260 / 3,593,660 | 1,813,130 / 2,878,970 / 2,946,470 |
| Timer shutdown | 180 / 620 / 1,420 | 320 / 650 / 910 |
| Work drain API interval | 3,415,110 / 12,046,675 / 20,687,999 | 3,349,200 / 11,942,815 / 20,587,580 |
| Gate release to drain API return marker | 77,010 / 220,895 / 429,820 | 98,310 / 170,450 / 341,750 |
| Gate release to drain-thread join | 124,520 / 262,860 / 493,930 | 140,050 / 217,010 / 396,760 |

The drain interval includes the deliberate 3/20 ms blocked hold. Timer
firing depends on the tick, and shutdown measures an expired timer rather
than a long-running handler. Gate-to-return/join includes scheduling and
instrumentation. Held windows and source effects differ from other controls;
these values establish no API speed ranking, worst-case drain bound or
compiled component cost. Longer/unbounded rearming and external producers
are outside this finite two-invocation setup.

## Evidence and exact console recovery

[measurements.csv](measurements.csv) is 19,750 bytes: 24 records, 222 union
columns. It preserves all 203 distinct source fields in each of 16 cases,
three exact notice rows, both guest verdicts, totals and two protocol groups.
Extraction validates the complete matrix, native contexts and waits,
running/pending masks, both drain outcomes, callback event ordering and the
closed final observations. Post-join task states remain telemetry rather
than asserted final-exit or stack-quiescence predicates.

Inspection of the complete console found the three clock notices splitting
case 3's `drain_held_timer_calls` and `drain_held_work_calls`. The extractor
removes only those exact CRLF fragments at checked case/neighbor positions
in a parsing copy. Full fragments remain JSON-encoded in separate CSV rows
and unchanged in raw. The runner's line-filtered summary omits continuations
and cannot supply all fields. No broad filter or extra guest run was used
for extraction.

The one results directory retains six gzip files, 25,635 bytes: complete
console, commands, build, runner, summary and host identities. This analysis
and its adjacent CSV cover the entire created run. Duplicate plaintext is
removed only after publication; all compressed raw remains.
