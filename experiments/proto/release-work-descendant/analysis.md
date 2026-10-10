# Parent work and its descendant require separate joins

This analysis cites `results/px1-release-work-descendant-20261010a/`.
[measurements.csv](measurements.csv) contains 64 KVM case records and one
module-total record, 42,957 bytes. Compressed raw remains in that directory.
The run answers the next question from
[deferred-release-work](../deferred-release-work/README.md): whether finishing
release-created work also finishes the work it creates elsewhere.

## Setup and execution

The unchanged small native probe runner built this directory's C module with
the existing test kernel's Kbuild and its C++ client with GCC/G++ 13.3.0,
Ubuntu `13.3.0-6ubuntu2~24.04.1`, using C++17, O2, static linking, pthreads,
Wall/Wextra/Werror. GNU ld was 2.42; QEMU was 8.2.2, Debian
`1:8.2.2+ds-0ubuntu1.18`. The guest identified itself as Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3,
2026. It ran with `-enable-kvm -cpu host -smp 4 -m 512`, the existing image
read directly, and a small temporary initramfs. No canonical image, IR or BTF
was copied; no whole-image batch was launched. This is native execution,
with no eBPF admission or actual component-code reclamation claim.

Each case has one reference-counted object held by the control file. One
anonymous victim file holds a reference until ordinary user-task final `fput`
runs its release method during return processing. Release registers a parent
work item with another real object reference. The parent enters and sleeps
on a completion gate. In pending-child mode, a separate blocker already holds
the child queue and its own object reference. In running-child mode there is
no blocker.

The client begins JOIN_PARENT, which releases the parent's gate and calls
`flush_work(parent)` or `flush_workqueue(parent_queue)`. Before returning,
the parent takes a child-owned reference and registers a distinct child item
on a distinct queue. Running mode also waits for child entry, which proves
the child has started before the parent finishes; it does not wait for child
completion. The parent gives up its reference and returns. The client takes
a middle snapshot after the join returns. The held child cannot finish yet.

Only then does JOIN_CHILD flush or cancel the child. A hard hrtimer supplies
a deliberate 3 or 20 ms hold unless the pending child is cancelled without
execution. JOIN_CHILD also joins the fixture blocker and timer. Close frees
remaining storage and both queues. The experiment uses one client thread,
no independent enqueue after the parent join, and no re-enqueue of either
item. The first and second items are separate work objects, unlike the earlier
[overlapping work-item migration probe](../workqueue-join-scope/README.md).

## Measured results

The 64-case matrix is child state × parent join × child join × hold, with
four repeats for each combination. Before the parent join, every victim
release had finished, every parent was sleeping with one owned reference,
and no child had been queued. Every DROP call-body snapshot had release=0
and parent entries=0; release began after its fput endpoint. The ordinary
return to user space preceded the held snapshot.

| Child held state | Parent join | Cases | Parent drain, min–max | Child after parent join |
| --- | --- | ---: | ---: | --- |
| Pending | Item flush | 16 | 50.760–163.420 us | pending=1, busy=1, owned=1 |
| Pending | Queue flush | 16 | 45.510–263.770 us | pending=1, busy=1, owned=1 |
| Running | Item flush | 16 | 123.790–246.780 us | active=1, busy=2, owned=1 |
| Running | Queue flush | 16 | 120.580–285.980 us | active=1, busy=2, owned=1 |

All middle snapshots had parent completed=1, active=pending=busy=owned=0;
child completed=0, owned=1, queued=1; timer wakes=0. Object references were
three in pending mode (control, blocker, child) and two in running mode
(control, child). The parent-owned reference had been replaced by an actual
child-owned reference, not lost or merely represented by a counter. The
recorded parent body endpoint preceded the parent join endpoint in every
case. Item flush returned true in its 32 cases. Queue flush is void; its
zero `parent_join_rc` field is unused, not a Boolean result.

| Child state | Child join | Requested hold | Cases | Complete child drain, min–max |
| --- | --- | ---: | ---: | ---: |
| Pending | Flush | 3 ms | 8 | 3.094790–3.150320 ms |
| Pending | Flush | 20 ms | 8 | 20.112230–20.263070 ms |
| Pending | Cancel | 3 ms, unused | 8 | 58.700–127.890 us |
| Pending | Cancel | 20 ms, unused | 8 | 57.620–183.300 us |
| Running | Flush | 3 ms | 8 | 3.109280–3.272490 ms |
| Running | Flush | 20 ms | 8 | 20.140270–20.274030 ms |
| Running | Cancel | 3 ms | 8 | 3.121830–3.210150 ms |
| Running | Cancel | 20 ms | 8 | 20.159880–20.405260 ms |

Parent drain intervals include releasing the parent's gate, scheduling it,
queuing the child, and, in running mode, establishing child entry. Child drain
intervals include blocker/timer cleanup. Neither table isolates a workqueue
API's intrinsic cost. The fput body took 0.270–1.900 us; release took
4.660–102.310 us; the whole DROP syscall took 11.540–123.580 us. The gap from
parent join endpoint to child join entry was 2.170–19.610 us. The child was
still held at the intervening middle snapshot.

All 16 pending cancellations returned true and skipped the child body.
All 16 running cancellations returned false and waited for the child body.
Both flush combinations ran their 32 child bodies. Every executed child
ended after its timer wake and before JOIN_CHILD ended. Body endpoints are
instrumentation markers; the native work joins establish callback return.
Every final snapshot had one control reference, no work-owned references,
no active/pending/busy parent or child, and no blocker reference/activity.
Both work objects still stored their original callback addresses, removed
by freeing storage at close.

Module counts were 64 objects created/freed, 64 files/releases, 64 parents
and 64 children queued, 64 parent entries/completions, 48 child entries/
completions, 64 reference acquisitions/returns for each of parent and child,
32 blocker entries/completions, 48 timer wakes, and 64 joins of each kind.
Live objects=0. The client reported 64 passes; module removal succeeded;
`PX1_EXIT=0`; no WARNING, Oops or kernel BUG was reported.

## What this establishes and what remains open

Native `flush_work` waits for the named work instance, while
`flush_workqueue` accounts for work belonging to that queue. The source in
`kernel/kernel/workqueue.c` explains this scope; causal ancestry does not
make a second queue part of the first. `kernel/fs/file_table.c` explains the
deferred final release via `task_work_add(..., TWA_RESUME)`; the experiment
did not independently trace task-work dispatch.

Even after the original file and its release-created parent are finished,
a descendant registration retains a callback and a real reference. For the
compiled runtime's effect ledger, finishing the producer must be followed by
handling the registrations that producer emitted. This bounded native setup
does not implement that ledger, change the switching protocol, retire module
text, or establish safety with racing producers or arbitrarily deep chains.
Native module and control references keep code and observation storage alive.

## Raw and extraction

The raw directory contains `build.log.gz`, `console.log.gz`,
`commands.json.gz`, `summary.txt.gz` and `compiler-qemu.txt.gz`, totalling
34,292 bytes. Build succeeded on the first attempt. Raw console switched to
kvm-clock at 1.088211 s. A 3.240930 s remote CPU-read watchdog notice split
case 14's `middle_drop_begin_ns`. Three TSC instability/skew notices at
4.240755–4.245753 s split case 26's `middle_child_join_begin_ns` and
`middle_wake_ns`. No later clock-source switch was reported. Timing ranges
include this guest clock and scheduling behavior; they are not performance
claims for compiled components.

The extractor joins only those four exact observed inserted messages in its
parsing view. Compressed raw stays unchanged. It checks all 132 observed
fields per case, the full matrix, actual reference and work states, temporal
ordering and final module counts before writing the adjacent CSV. The final
CSV was regenerated and compared byte for byte before publication.
