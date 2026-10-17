# Analysis of the native timer/workqueue shutdown run

Run: [`results/px1-timer-workqueue-shutdown-20261010a/`](../../../../../results/px1-timer-workqueue-shutdown-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 24 cases,
27 columns and 2,906 bytes, extracted from `console.log.gz`. It is the
committed small data for this run. `commands.json` records the actual build
and KVM invocation; `build.log.gz` contains the successful silent Kbuild's
empty output. `compiler-qemu.txt.gz` records host versions and
`statistics.json.gz` retains derived timing summaries. Raw output remains
compressed and untracked; none was deleted.

## What ran

The shared runner built this module against the existing kernel build tree,
then loaded and unloaded it in real KVM: four vCPUs, 512 MB, `-cpu host` and
`-enable-kvm`. The existing bzImage was read directly. Guest identity was
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built Sat Oct 3 23:25:12 UTC 2026 with GCC
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host module compiler was GCC
13.3.0; QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). This native diagnostic
provides no eBPF admission or compiled-kernel execution evidence.

Each case allocates a private ordered workqueue and initializes an old work
callback and retained tag `0x56780000 + index`. A timer expires and queues
that work. For queued cases, an unrelated blocker has already entered its
completion wait on the ordered queue. For running cases, the old work enters
its own wait before the removal API. Completion acknowledgments establish
these states; there is no guessed delay to infer entry. The gate remains closed
until after API return and inspection. The timer callback signals after enqueue;
the synchronous timer operation also joins any remaining callback execution.

A separate kthread waits for a release request, sleeps 10 ms, then opens the
gate. The controller requests release and calls `flush_workqueue`. The work
reads its retained tag before/after its wait and calls `mod_timer` for 100 ms
later. A second timer callback only records a tag and completes an observation;
it deliberately does not produce another work generation. This bounded cycle
avoids a continuing producer while measuring the reopened timer. The timer and
queue remain allocated during that observation. After every case, synchronous
timer shutdown precedes queue destruction and releaser join. All code and state
remain mapped; no dangling reference is deliberately created.

## Observed results

| Policy | Cases | Work pending / active immediately after API | Old work bodies | Later timer callbacks | Drain min–max, ms |
|---|---:|---:|---:|---:|---:|
| Queued, delete_sync | 6 | 1 / 0 each | 6 | 6 | 11.043–14.421 |
| Queued, shutdown_sync | 6 | 1 / 0 each | 6 | 0 | 11.115–15.378 |
| Sleeping, delete_sync | 6 | 0 / 1 each | 6 | 6 | 11.099–14.075 |
| Sleeping, shutdown_sync | 6 | 0 / 1 each | 6 | 0 | 10.827–14.450 |

All initial enqueues returned true. All removal calls returned zero: the first
timer had expired and had no pending arm. In all 24 cases its pending flag was
zero immediately after removal. Its function field remained set after deletion
and was NULL after shutdown. Neither operation changed the held work state.
Queued old bodies entered after timer API return; sleeping bodies resumed
after it. Every before/after tag matched, including all 12 future timer tags.
There were 24 work entries and 36 timer entries total.

All 24 `mod_timer` calls returned zero. After deletion the pending flag became
one and a future callback ran; after shutdown it remained zero and no later
callback was observed. Thus the identical return value did not distinguish a
new arm from an ignored arm. Deletion controls observed their future callback
102.001–108.119 ms after workqueue flush returned. Shutdown controls timed out
after 151.322–167.030 ms. Final synchronous cleanup and queue destruction
left all timer pending/active-work/function counts zero and one completed work
entry per case. No module warning, Oops or kernel BUG occurred;
`PX1_RESULT cases=24 status=pass` and `PX1_EXIT=0` were recorded.

`api_ns` brackets only the timer operation. Its observed 80–200 ns includes
clock reads, with no held timer callback to drain. `drain_ns` spans the release
request through flush return; it includes the imposed sleep, execution and
scheduling. The work body recorded its end 10.775–15.327 ms after timer API
return; this is before the body's final return, so that timestamp alone is not
quiescence. Flush and final queue destruction provide the actual joins.
Neither these times nor six repetitions establish a latency bound or a stable
performance comparison. The guest selected kvm-clock and printed a boot-time
clocksource watchdog remote-CPU read timeout; timing precision is limited by
guest/host scheduling. The out-of-tree module taint is visible in raw output.

## Interpretation and limits

The inspected [timer source](../../../../../kernel/kernel/time/timer.c),
`timer_shutdown_sync` documentation, explicitly describes timer-to-work and
work-to-timer circular dependencies and orders shutdown before queue destruction.
The [workqueue source](../../../../../kernel/kernel/workqueue.c) documents destruction
as draining currently pending work and implements `drain_workqueue` before
releasing storage. This experiment separates the obligations: timer shutdown
closes future timer producers, but old work still owns a callback in its queued
item or executes old code on a worker stack. Queue drain is needed before
retiring that code/data. Ordinary deletion followed by work drain permitted
the old work to restart the timer in all controls.

This study knows every timer and work item. It does not discover registrations,
replace a function, physically reclaim old code, generate BTF migration, test
PREEMPT_RT, externally arriving producers, delayed work or arbitrary Linux
dependency graphs. The callback's second firing is intentionally an observation
only. A flush generally need not cover later work generations; here timer
shutdown, a single work generation and no external producers make that bounded
drain meaningful. Full teardown still uses shutdown then destruction, with no
queue access after destruction. Source API guarantees and measured bounded
interleavings are distinct from a global reference proof.

## Extraction

[extract.py](extract.py) reads the compressed console without rewriting it,
finds each row after its printk prefix and checks the exact field list, case
order, retained tags, counts, successful guest completion and final cleanup.
All rows were intact; no serial-log repair was needed. CSV uses LF endings.
Temporary module/initramfs files were removed by the runner; no canonical IR,
BTF or image was copied. Only this small module probe ran, with no whole-image
batch or product changes.
