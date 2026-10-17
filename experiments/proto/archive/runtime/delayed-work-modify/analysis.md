# Analysis of modification as a delayed-work producer

Raw run: [`results/px1-delayed-work-modify-20261010a/`](../../../../../results/px1-delayed-work-modify-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 48 cases,
29 columns and 5,014 bytes. It is this run's committed key data.
`console.log.gz` retains the guest output, `commands.json` the actual build
and KVM commands, and `build.log.gz` the successful silent Kbuild's empty
output. `compiler-qemu.txt.gz` records host versions and `statistics.json.gz`
retains derived summaries. Raw remains compressed and untracked; none was
deleted.

## Setup and identity

The shared small-probe runner built the native diagnostic module and loaded
and unloaded it in real KVM, four vCPUs, 512 MB, `-enable-kvm -cpu host`.
It read the existing kernel image directly. The guest was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built Sat Oct 3 23:25:12 UTC 2026 with GCC
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Module compilation used GCC
13.3.0; QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). No eBPF program was
built, admitted or executed. These are native Linux API observations only.

Each case creates a private ordered workqueue and one delayed item with old
native callback and tag `0x89ab0000 + index`. An unrelated blocker acknowledges
entry before waiting on a completion. A producer kthread captures the queue
and delayed-item references and acknowledges readiness before setup continues.
The four states are: initialized idle; a 500 ms delayed enqueue subsequently
canceled; the same enqueue subsequently disabled; or that enqueue left pending
on its timer. Initial enqueue/removal is manual test setup, not a migration.

After recording timer/work pending state, the controller releases the producer
to call `mod_delayed_work` with zero or 50 ms delay. The producer records its
Boolean and elapsed time, then exits. The controller joins it before inspecting
the modified item's state. The blocker remains held, ensuring no target body
has entered even when zero delay submits work immediately. It then opens the
gate and waits for the target body, with a nominal 120 ms timeout. The callback
records entry count, clock and retained tag, and does not self-requeue.

Synchronous cancellation joins any final body return after its completion
acknowledgment. Disabled controls then enable the item and explicitly call
`mod_delayed_work(..., 0)`, waiting up to 200 ms for one new body. This resume
is a new test submission, not replay of a canceled deadline or a retained
rejected request. Final synchronous cancellation precedes queue destruction
and state reuse. All queue, timer, callback and data storage stay live throughout.

## Observed results

Six repetitions of each state/delay pair, 12 cases per row:

| Before modification | modify return | Work pending after modification | Original-attempt callbacks | Explicit resume callbacks |
|---|---:|---:|---:|---:|
| Idle | false, 12 | 1 each | 12 | 0 |
| Canceled | false, 12 | 1 each | 12 | 0 |
| Disabled | false, 12 | 0 each | 0 | 12 |
| Timer pending | true, 12 | 1 each | 12 | 0 |

All 24 initial cancellations/disables returned true, removing the pending
500 ms instance. Only the 12 untouched pending controls had work/timer pending
before modification. They had 500 ticks remaining in every case. The guest
converted 50 ms to 50 ticks. For all 18 enabled nonzero-delay modifications,
the timer was pending with 49–50 ticks remaining at inspection. The six
pending-timer nonzero updates therefore replaced the remaining 500 ticks,
rather than leaving the old expiry. All 18 enabled zero-delay modifications
left work pending but no timer pending, and no entered callback until blocker
release. All 12 disabled attempts left both flags zero, including six with
zero delay.

Thus false described two different outcomes: 24 new schedules and 12 ignored
submissions. True described 12 changes to already-pending work. After disabling,
the post-observation cancellation preserved the disable hold. All 12 subsequent
enables returned true; all explicit zero-delay resume modifications returned
false and each executed once. There were 48 callback entries total: 36 from
original modifications and 12 from resumes. Every tag matched. Final
cancellation returned false in every case; timer/work pending counts were zero
before queue destruction. No code or data was freed while its producer held
captured references.

CSV `state` values 0/1/2/3 denote idle/canceled/disabled/pending; `policy`
encodes `2 * state + nonzero_delay`. `remove_rc`, `enable_rc` and `resume_rc`
use -1 when the corresponding operation was not performed. `remaining_before`
and `remaining_after` use -1 when no timer was pending, rather than reading a
stale expiry field. They are tick differences, not nanoseconds.

## Timings and their limits

`modify_ns` brackets the producer's call, including clocks. Enabled successful
modifications took 0.770–3.500 us. Disabled zero-delay modifications took
0.290–49.900 us, with a single 49.900 us sample; disabled nonzero-delay
modifications took 0.270–0.900 us. The long ignored call is retained in the
CSV; no cause is attributed from this bounded run. These times establish no
steady-state cost comparison or maximum latency.

For enabled zero-delay cases, `callback_delay_ns` was 53.190–134.760 us
from the original modification call's start to body entry. It includes producer
join, inspection and blocker release; zero delay means queueing immediately,
not bypassing the held queue or executing synchronously. Enabled 50 ms cases
entered 50.186–51.053 ms after modification began. Disabled attempts observed
no body for 120.434–124.865 ms, including timeout granularity and scheduling.
Their explicit resumes completed 47.960–292.840 us after enable began.

For those disabled rows, `callback_delay_ns` deliberately remains measured
from the original ignored attempt to the eventual resumed body. Its
120.671–124.999 ms includes the no-body observation and reopening; it does
not mean the ignored request later executed. `resume_ns` gives the separate
enable/new-modification/completion interval. Body completion precedes final
body return; the subsequent synchronous cancellation provides the join.

The guest selected kvm-clock, then marked TSC unstable due to inter-CPU skew
near the run's end. The out-of-tree module taint remains visible. This limits
timing interpretation and gives no functional failure: the run recorded
`PX1_RESULT cases=48 status=pass`, `PX1_EXIT=0`, and no WARNING, Oops or
kernel BUG. All serial rows were intact; no parsing repair was needed.

## Cause and retirement implication

The inspected [workqueue implementation](../../../../../kernel/kernel/workqueue.c)
first calls `work_grab_pending` to claim an idle item or detach a pending timer
or queued item. That operation's prior-pending Boolean becomes the modification
return value. Only afterward does `clear_pending_if_disabled` decide whether
to suppress the submission. Enabled items reach `__queue_delayed_work`:
nonzero delay arms a timer, while zero delay submits directly to the workqueue.
This ordering explains why new scheduling and disabled suppression both
returned false, and why zero delay did not override the disable hold.

For the effect ledger, modifying a delay is also a producer that can create
new work after cancellation. Explicit disabling closed this API in the tested
states, but it did not release producer-held references. The producer was
joined separately. A Boolean cannot serve as a universal scheduling verdict
or request count; source state and concrete timer/work effects must retain
their own meaning through compiler lowering and retirement.

This study does not enter the target body during modification, switch a
function, physically reclaim code, generate BTF migration, preserve deadlines
across replacement or recover rejected requests. Self-requeue, a running-body
successor, multiple producer races, PREEMPT_RT and generic reference discovery
are untested. The old callback stays mapped and its address remains in its
own initialized container until module unload. No global reference proof is
claimed.

[extract.py](extract.py) reads the unchanged compressed console, verifies exact
fields/order, tags, entry counts, final pending state and terminal completion,
then writes LF CSV. CSV size, links, compressed streams and temporary module/
initramfs cleanup were checked. No canonical IR/BTF/image was copied, no
whole-image batch ran and no product code changed.
