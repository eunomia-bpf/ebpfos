# Timer shutdown prevents rearming but does not drain an RCU work producer

## Question and native setup

The [preceding RCU control](../../runtime/exit-rcu-descendants/README.md) left callbacks
pending after final task exit, a grace period and a first callback barrier.
This follow-up crosses callback classes: an RCU callback queues sleeping
work, which can rearm a timer whose handler can queue work again.

The small native module owns one RCU head, one ordinary work item, one
timer and one private wait queue. A static C++ client drives serialized
ioctls. Each case initializes the work and timer, arms the timer 60 seconds
ahead, calls `cancel_work_sync` on the still-empty work, then queues one
RCU callback. No external root producer remains after that single queue
operation. The RCU callback calls `schedule_work`; the work retains its
actual native worker task, records context and waits on a private gate
just before `mod_timer`. The controller calls `rcu_barrier`, then waits
until the real work registration is linked and the worker is sleeping.

Under the private queue lock, the observer verifies the entry's actual
worker identity and retains entry/function identities across the hold and
timer operation. Its task reference keeps the native structure live.
State and `on_cpu` are separate readings, not an atomic instruction trace.
The uninterruptible wait has state 2, off CPU, one entry and running-work
bit 2. Callback counters/context and the private gate establish the
specific suspended invocation; no claim is made about all workqueue tasks.

There are 24 cases, mode 0/1/2 × hold 3/20 ms × repeat 0–3:

| Mode | Native timer operation | RCU and work ordering |
|---|---|---|
| 0, deletion control | `timer_delete_sync` while work is parked | Drain RCU, delete, release/drain work |
| 1, shutdown while parked | `timer_shutdown_sync` while work is parked | Drain RCU, shut down, release/drain work |
| 2, shutdown before producer | `timer_shutdown_sync` before `call_rcu` | Shut down, queue/drain RCU, release/drain work |

Every timer operation starts with one pending timer and returns 1. After
the held observation and timer operation, the parent opens the work gate,
then calls `cancel_work_sync`. The work attempts `mod_timer` once, records
pending/function state and an end marker before its C return. Native
synchronous cancellation supplies its frame-completion boundary; the
marker alone is not used for that purpose. After another 3/20 ms observation
window, final `timer_shutdown_sync` removes the control's rearmed timer.
The task reference is then dropped; storage is reused only after those
drains. The controller's open file retains module ownership throughout.

The timer handler's source queues this work, but its 60-second expiry never
occurs in this experiment. This is a rearm-boundary control, not a measured
actively firing timer/work cycle. No callback is replaced, no timer/work
function field is manually cleared, and no kernel source or product file
is changed. All callbacks stay native and resident until ordinary unload.

## What ran

Only `results/px1-rcu-work-timer-shutdown-20261010a/` was created. The
unchanged [focused runner](../../runtime/rcu-function-switch/run.py) builds the module
with native Kbuild and the client with static C++17, then runs QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. It reads the existing canonical
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. The temporary
initrd contains only the small module/client and BusyBox. No canonical
IR, BTF or image was copied; no whole-image batch ran.

The actual image is **Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC**, built **Sat Oct 3 23:25:12 UTC 2026**, GCC Ubuntu
**13.3.0-6ubuntu2~24.04.1**, GNU ld **2.42**. Recorded host identities
are GCC/G++ 13.3.0, ld 2.42 and QEMU **8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18)**. The build, runner and extraction succeed
on their first attempts. Both guest verdicts report 24 cases; the client
reports 24 RCU callbacks, 24 work callbacks and zero timer callbacks,
followed by module unload and `PX1_EXIT=0`. No WARNING/Oops/kernel BUG or
guest failure appears. No verifier load, eBPF code, function switch or
retirement implementation is exercised.

The guest switches to `kvm-clock` at 1.314977 s and retains a watchdog
remote CPU 3 read timeout at 3.104600 s. Stack-depth messages from
kwatchdog and BusyBox are informational. All notices remain in the complete
raw console; timings below provide neither a latency bound nor a compiled
runtime performance estimate.

## Results and source contracts

| Observation | Delete, 8 cases | Shutdown while parked, 8 | Shutdown before RCU, 8 |
|---|---:|---:|---:|
| Later RCU callback queues work after early cancellation | 8 | 8 | 8 |
| Parked work survives RCU barrier and hold | 8 | 8 | 8 |
| Work rearm returns 0 | 8 | 8 | 8 |
| Timer pending after work drain and observation window | 8 | 0 | 0 |
| Timer function present after work drain | 8 | 0 | 0 |
| Work function retained after its drain | 8 | 8 | 8 |
| Pending timer removed by final cleanup | 8 | 0 | 0 |

Before the root is queued, every work item is idle, with zero callback
counts. Its empty `cancel_work_sync` returns false. The later RCU callback
successfully queues work in all cases. Mode 2 has already shut down the
timer before that root queue, yet the RCU producer still runs and starts
work. Timer shutdown is not a drain or disable operation for this independent
producer. The known single root is drained separately with `rcu_barrier`.

All three parked/held/stopped snapshots retain one native entry and
function with calls=1, returns=0, worker state 2/off CPU and the gate closed.
The RCU callback observes softirq mask 256 and `in_task=0`; work observes
task context, preemption count zero and IRQs enabled. These are actual
context observations; the RCU callback does not sleep. Only the work does.

The deletion controls stop the current timer but leave its function intact.
After the gate opens, all eight work callbacks successfully enqueue it
again. [timer_delete_sync](../../../../../kernel/kernel/time/timer.c) requires
the caller to prevent restarting; it does not close this live rearm path.
[timer_shutdown_sync](../../../../../kernel/kernel/time/timer.c) prevents rearming
and silently ignores attempts. The other 16 callbacks therefore leave the
timer inactive with NULL function, even though `mod_timer` returns zero in
all 24 cases. That return value alone does not distinguish new activation
from a suppressed rearm. Pending state and the function field do.

Final `cancel_work_sync` returns false in all 24 cases. Its contract
returns true if the work was pending, rather than reporting whether an
invocation existed or whether waiting occurred. Every work end marker falls
inside the bracketed cancel interval, and the post-call observation has
work-busy zero, returns=1 and no wait entry. The timestamps bracket the
API and instrumentation; they do not locate an internal sleep instruction.
[Native workqueue source](../../../../../kernel/kernel/workqueue.c) supplies the
synchronous completion argument, conditional on no later racing enqueue.
Mode 0 still has a timer that could produce work after the observation
window, so that condition is not closed for future time until cleanup.

After cleanup, all 24 cases have no pending timer, no busy work and no
private wait registration. The timer function is NULL, while the allocated
work object still stores its original function. That inactive pointer is
not erased by cancellation. No code is retired or freed while these objects
are inspected; the result is not an inventory of every kernel holder.

## Timings and limits

Elapsed minimum / median / maximum in ns, eight samples per row:

| Interval | Mode | Minimum | Median | Maximum |
|---|---|---:|---:|---:|
| RCU barrier | Delete | 7,622,970 | 98,256,125 | 109,535,660 |
| RCU barrier | Shutdown while parked | 98,229,370 | 98,486,780 | 100,244,540 |
| RCU barrier | Shutdown before RCU | 96,610,960 | 97,539,505 | 98,504,690 |
| Timer operation | Delete | 390 | 980 | 1,370 |
| Timer operation | Shutdown while parked | 200 | 685 | 1,290 |
| Timer operation | Shutdown before RCU | 120 | 130 | 150 |
| Work cancellation | Delete | 6,290 | 111,340 | 170,690 |
| Work cancellation | Shutdown while parked | 68,090 | 103,515 | 201,170 |
| Work cancellation | Shutdown before RCU | 81,490 | 110,465 | 130,310 |

Timer timings measure a pending, nonexecuting timer and include the clock
calls around the operation. Mode 2 measures a different phase from modes
0/1. Work cancellation includes scheduling and the remaining work body
after the gate opens. Work duration includes the deliberate hold and all
observer work. These phase differences and retained clock notice do not
support a causal API speed ranking or worst-case shutdown bound.

For this known producer graph, shut down timer rearming and drain the
single RCU producer before the final work drain. Either producer can be
closed first here: mode 1 drains RCU before timer shutdown, mode 2 shuts
down the timer before draining RCU. Both still need the work completion
boundary. An external root producer or an actively firing timer adds
obligations not measured here. The [effect-ledger lesson](../../../../../archive/lessons/effect-ledger-retirement.md)
retains the existing source-based producer/drain requirement; this adds
native evidence without changing product rules, budgets or verifier semantics.

## Evidence and exact console repair

[measurements.csv](measurements.csv) is 21,774 bytes: 31 records, 175 union
columns. It retains all 157 original fields in each of 24 cases, two guest
verdicts, one derived totals row, three protocol groups and the exact serial
insertion. Extraction checks the full input matrix, native wait identities,
callback contexts, timer states/functions, all API return values, partial
source ordering and completed drains. Worker task state after completion
is saved as telemetry, without treating a continuing kernel worker as a
dead task or a permanent quiescent state.

Inspection before extraction found the watchdog notice splitting case 4's
`stopped_task_matches`. Only that exact CRLF fragment is removed from a
parsing copy at checked case/neighbor positions. It stays JSON-encoded in
its own CSV record and unchanged in raw. The runner's line-filtered summary
omits the continuation and cannot supply all fields. No broad filter or
extra guest run was used for extraction.

The raw directory retains six gzip files, 28,581 bytes: complete console,
commands, build log, runner, summary and host identities. This analysis
and adjacent CSV cover the entire created run. Duplicate plaintext is
removed only after publication; all compressed evidence remains.
