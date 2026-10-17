# Analysis of delayed-work cancellation, disabling and nested holds

Raw run: [`results/px1-delayed-work-disable-20261010a/`](../../../../../results/px1-delayed-work-disable-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 36 cases,
33 columns and 5,198 bytes. It is the committed key data for this run.
`console.log.gz` retains the guest output; `commands.json` records the actual
build and KVM commands. `build.log.gz` is empty output from successful silent
Kbuild. Host versions are in `compiler-qemu.txt.gz`; derived timing summaries
are in `statistics.json.gz`. Raw remains compressed and untracked; none was
deleted.

## What ran

The existing small-probe runner built this native module and loaded/unloaded
it in real KVM, four vCPUs, 512 MB, `-enable-kvm -cpu host`. The existing
image was read directly. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built Sat Oct 3 23:25:12 UTC 2026 with GCC
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. The module compiler was GCC
13.3.0; QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). This is native Linux
API evidence only; no compiled eBPF admission or execution was attempted.

Each case initializes a private ordered workqueue and a delayed work item
whose native body reads tag `0x789a0000 + index`. A producer kthread captures
the queue/item references and acknowledges readiness before initial enqueue.
For pending cases, the first enqueue uses a 500 ms delay; timer pending and
zero callback entries are inspected before removal. For running cases, delay
zero submits directly, and the body acknowledges entry before waiting on a
completion. The producer then receives a release request, sleeps 10 ms and
opens that gate. This permits synchronous removal to join the initial body
without deadlocking the test.

The controller calls `cancel_delayed_work_sync` or
`disable_delayed_work_sync`, recording only that first operation's time. Nested
cases call disable a second time after the first has returned. The producer's
later enqueue is released only after removal and work-state inspection. It
attempts a 50 ms delayed enqueue, records the return and clock interval, then
exits. The controller joins the producer before any reopening or destruction.
All code and queue/item/state storage remain live.

After a nominal 120 ms observation, another cancellation joins any remaining
body. In nested cases an additional cancellation is recorded, then the first
enable and a 20 ms enqueue attempt test whether one hold remains. Finally,
disabled cases release their last hold and explicitly submit one new 20 ms
instance, waiting up to 200 ms for its body. This is a new test enqueue, not
automatic replay of the canceled timer or rejected producer request. Final
synchronous cancellation joins the body before queue destruction and state
reuse. No callback self-requeues and no other producer exists.

## Observed behavior

Six cases per row; `api_rc` describes pending state before removal:

| Initial state / operation | api_rc | Entries after API | Later producer accepted | Later callbacks | Explicit resumed callbacks | Final callback entries |
|---|---:|---:|---:|---:|---:|---:|
| Pending / cancel | 1 each | 0 | 6 | 6 | 0 | 6 |
| Pending / disable once | 1 each | 0 | 0 | 0 | 6 | 6 |
| Pending / disable twice | 1 each | 0 | 0 | 0 | 6 | 6 |
| Sleeping / cancel | 0 each | 1 each | 6 | 6 | 0 | 12 |
| Sleeping / disable once | 0 each | 1 each | 0 | 0 | 6 | 12 |
| Sleeping / disable twice | 0 each | 1 each | 0 | 0 | 6 | 12 |

All APIs returned with work pending and active-body counts zero. In particular,
a zero removal return for a sleeping callback did not mean no drain occurred:
it described the lack of a pending instance while its entered body was joined.
All 12 accepted late enqueues left a timer pending at the inspection and later
executed the same old body. All 24 rejected attempts had no timer pending and
no callback during the observation. All 24 final enables and explicit resumed
enqueues returned true and each produced one callback.

All 12 second disables returned false: the first had already removed or joined
the instance. Each still raised the disable count. Recorded cancellation while
disabled returned false without consuming these holds. The first enable then
returned false and the partial-release enqueue returned false in every nested
case. The second enable returned true and scheduling succeeded. The earlier
post-observation cancellation likewise preserved the raised counts. No direct
inspection or mutation of the packed disable count was needed; the API behavior
demonstrated its retained depth.

There were 54 callback entries total: 18 initial entered bodies, 12 callbacks
from accepted late producers, and 24 explicit resumes. Every entry's before
and after tag matched. Final cancellation returned false in all cases; all
work/timer pending and active counts were zero before queue destruction.
The producer task was joined with its retained task reference before storage
retirement, including on error cleanup. The run recorded
`PX1_RESULT cases=36 status=pass` and `PX1_EXIT=0`, with no WARNING, Oops or
kernel BUG. The out-of-tree module taint is visible.

## Measured costs and limits

The first removal operation on pending instances took 0.450–1.810 us;
on sleeping bodies it took 10.333–12.053 ms. The latter includes the imposed
10 ms release sleep and guest scheduling; the request is sent before the API
call, so scheduling can overlap part of that hold. No maximum drain bound is
established. Accepted late enqueue calls took 0.600–2.680 us; rejected ones
took 0.170–1.110 us. Clock reads and native queue bookkeeping are included;
these small samples establish no throughput comparison.

Accepted late callbacks completed 50.337–53.800 ms after producer join and
observation start. Rejected attempts' timeout observations lasted
120.778–127.569 ms. Explicit resumed calls completed 20.731–21.242 ms after
final enable began, including the programmed 20 ms delay, enqueue and scheduling.
Body completions precede final body return; later synchronous cancellation is
the join used before storage retirement. The guest selected kvm-clock and
reported one watchdog remote-CPU read timeout. Scheduling and timer granularity
limit timing precision.

## Interpretation

The inspected [workqueue implementation](../../../../../kernel/kernel/workqueue.c)
routes synchronous cancellation through `__cancel_work_sync`, temporarily
adding a disable hold while removing and flushing the instance. It then calls
`enable_work` unless persistent disabling was requested. Persistent disable
keeps the increment, even when no work was pending. Enable decrements one hold
and returns whether the count reached zero. This explains both renewed enqueue
after ordinary cancellation and preservation of nested owners' holds.

An effect ledger must distinguish canceling current activity, closing future
submissions and releasing producer references. Explicit disabling solves the
second for this known item, but our producer still retained its queue/item
references until task exit. Neither successful cancellation nor rejected
scheduling justified freeing those references early. API return values describe
different state transitions: false disable still acquires a hold; false enable
still releases one without necessarily reopening scheduling.

The study does not switch code, physically reclaim a version, generate BTF
migration, preserve canceled deadlines or store rejected source requests. The
explicit resume does not establish correct rollback or request recovery.
Multiple producers, self-rearming, PREEMPT_RT, disable-depth overflow and
`mod_delayed_work` are untested. The old native callback remains mapped and
its own container still contains its callback address until module unload;
there is no automatic discovery, pointer-clearing or global reference proof.

[extract.py](extract.py) reads the unchanged compressed console, verifies exact
fields/order, retained tags, counts, terminal completion and final cleanup, then
writes LF CSV. All rows were intact; no serial repair was needed. CSV size,
links, compressed streams and temporary module/initramfs cleanup were checked.
No canonical IR/BTF/image was copied and no whole-image batch or product change
was made.
