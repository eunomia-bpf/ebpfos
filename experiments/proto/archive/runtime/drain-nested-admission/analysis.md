# An entry gate can block the work its drain depends on

`results/px1-drain-nested-admission-20261010a/` is the native KVM execution of
[probe.c](probe.c). It measured 24 cases in which an old parent remained active
because its required descendant was blocked by closed admission. The other
24 cases completed the old call and published a new generation before the
observation window. The adjacent [measurements.csv](measurements.csv) contains
all 48 cases, the module result and separately labeled derived totals (50
records, 11,375 bytes). [extract.py](extract.py) checks queue/count snapshots,
policy outcomes, generation tags and timestamp order. All 36-field rows were
intact; no raw output needed repair.

## Small native setup

The module supplies a minimal admission policy using native Linux spinlocks,
wait queues, completions and kernel threads. Entries use `prepare_to_wait`,
`schedule` and `finish_wait`; admission and active counts share a spinlock.
An entry increments the active count when admitted and decrements it on exit.
The gate's generation starts at 1. These are measured native routines and
generation tags, not an actual loaded/replaced component or different compiled
function bodies.

A root kernel thread enters while the gate is open and remains active. A
manager closes admission and waits on a separate drain queue for active=0.
An unrelated late thread then attempts an ordinary entry. Its blocked
completion is emitted after enqueueing a native wait entry. Only after that
does the controller let the parent request its required descendant.

For `path=0`, the parent calls the descendant directly on the same task.
For `path=1`, it passes a pointer to a stack-resident permission record to a
separate child thread and waits for its completion. The record contains the
parent's generation and task pointer. The parent's frame and active entry
remain live until the child returns. The child is a measured kernel-thread
dependency; no workqueue, interrupt, timer or detached asynchronous lifetime
is inferred from it.

Three admission policies apply to the descendant:

| Policy | Behavior while gate is closed |
| ---: | --- |
| 0 | Block every entry |
| 1 | Permit a descendant only on the permission's parent task |
| 2 | Permit this explicitly delegated descendant using the parent's generation |

Unrelated entries receive no permission under any policy. An allowed descendant
still increments/decrements the active count. Its parent cannot exit before
it returns. The count briefly reaches 2 and then returns to zero before the
manager changes the generation to 2. Publication keeps the gate closed until
the controller reopens it for the unrelated late caller.

In an expected blocked case, the controller waits for the native nested wait
entry's blocked completion. In an allowed case, it waits for parent completion
and publication. It then sleeps for 3 or 20 ms and records gate state, wait
flags, active count, parent completion and publication. Actual entry-list
length is counted under the native wait-queue lock.

After a blocked snapshot, a diagnostic override permits only this descendant
to proceed with the old tag. It does not reopen ordinary admission or let the
manager publish while the parent is active. After parent completion and
publication, the controller reopens the gate and joins all threads using
`kthread_stop_put`. The override is an escape for this finite experiment,
not a demonstrated recovery protocol for arbitrary calls.

The matrix is three policies × two paths × two observation durations × four
repeats: 48 cases. No component or kernel source was changed outside this
prototype, and no code or object storage was retired.

## Queue, progress and generation results

| Policy | Direct cases / stalled | Delegated cases / stalled | Published before observation |
| --- | --- | --- | ---: |
| Close every entry | 8 / 8 | 8 / 8 | 0 |
| Same-task permission | 8 / 0 | 8 / 8 | 8 |
| Explicit descendant permission | 8 / 0 | 8 / 0 | 16 |

All 24 stalled snapshots recorded active=1, nested waiting=1, late waiting=1,
root returned=0, published=0, closed=1 and two actual wait entries. With direct
nesting, the parent itself waits at the entry gate. With delegation, the child
waits there while the parent waits on the child's completion. Same-task
permission did not admit that other task.

All 24 progressing snapshots recorded active=0, nested waiting=0, late
waiting=1, root returned=1, published=1, closed=1 and one wait entry. The gate
was kept closed deliberately after publication, so the unrelated caller's
exclusion is observed independently of whether the old call drained.

All 24 diagnostic overrides occurred after the observation window. Each
blocked descendant then entered, the parent returned, and the manager
published with recorded active=0. In all 48 cases, root and descendant tags
were 1; the late caller entered with tag 2 after reopening. Peak active count
was 2, final active count was zero, all calls returned and native entry queues
were empty after joins. All error counters were zero.

The module reported `cases=48 status=pass`; removal succeeded and the guest
reported `PX1_EXIT=0` before poweroff. A passing fixture verdict includes the
expected bounded stalls and their subsequent diagnostic release.

The bounded observations do not themselves prove an infinite hang. The
dependency under the unchanged closed policy follows from the fixture's code:
the manager waits for the parent to exit; the parent waits for its descendant;
the descendant waits for admission; and ordinary reopening is scheduled only
after the manager publishes. Without a policy change or external intervention,
that sequence has no actor that opens the descendant's gate. This is a property
of the tested admission design, not of Linux wait queues in general.

## Intervals and their limits

`nested_wait_ns` includes entry preparation, any blocked interval and wakeup
to admission. `drain_ns` runs from closure through publication and includes
late-thread startup, its blocking observation, the descendant request and
scheduling. In stalled cases it also includes the imposed observation and
override handoff. Progressing cases publish before the imposed observation.

| Policy/path | Samples | Nested admission minimum ms | Maximum ms | Closure-to-publication minimum ms | Maximum ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Close all / direct | 8 | 3.305920 | 24.972740 | 5.941390 | 28.748470 |
| Close all / delegated | 8 | 3.432030 | 22.995340 | 4.858910 | 31.292830 |
| Same-task / direct | 8 | 0.015500 | 9.690410 | 1.231590 | 29.891560 |
| Same-task / delegated | 8 | 3.485650 | 24.451430 | 5.086880 | 28.557330 |
| Explicit / direct | 8 | 0.011160 | 0.210580 | 0.488000 | 10.546640 |
| Explicit / delegated | 8 | 0.015660 | 0.567990 | 0.529630 | 6.015340 |

The 12 blocked cases with a 3 ms observation actually observed for
3.145920–3.737060 ms; their nested entry intervals were 3.305920–7.898440 ms.
The 12 blocked cases with a 20 ms observation observed for
20.138370–24.243430 ms; nested intervals were 20.310920–24.972740 ms.
The 9.690410 ms admitted same-task outlier and broad closure intervals do not
isolate admission bookkeeping from scheduling delays. These samples do not
establish ordinary-call cost, a universal drain bound or a performance ranking
between policies.

This tests one parent and one bounded descendant. There is no arbitrary
recursion, detached callback, multi-component cycle, migration or actual code
reclamation, eBPF compilation or verifier admission. The explicit permission
has fixture-supplied scope and lifetime; its general discovery, propagation,
revocation and compatibility with switching remain unimplemented.

## Raw evidence and environment

The first build and first KVM run succeeded. The unchanged
[small runner](../rcu-function-switch/run.py) built only this module using the
existing kernel build, then read its image in place with
`-enable-kvm -cpu host -smp 4 -m 512` and a small temporary initramfs. No
canonical image, IR or BTF was copied and no whole-image batch ran.
The guest was Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built 2026-10-03 23:25:12 UTC. Recorded tools were GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18).

The console switched to `kvm-clock` at 1.499075 s and reported a watchdog
remote CPU 1 read timeout at 1.969992 s; there was no subsequent clock-source
switch, WARNING, Oops or kernel BUG. Loading the native out-of-tree diagnostic
module tainted the guest.

Raw remains untracked and compressed under
`results/px1-drain-nested-admission-20261010a/`: `console.log.gz`,
`build.log.gz`, `commands.json.gz`, `compiler-qemu.txt.gz` and `summary.txt.gz`,
totaling 18,144 bytes. Commands and summary were compressed losslessly after
the run. The runner removed its temporary build/initramfs. This analysis and
adjacent CSV are published before any raw deletion; raw is retained.

## What it teaches

The earlier [entry-gate experiment](../../../../../archive/experiments/proto/archive/runtime/quiescent-entry-gate/README.md) excluded
fresh batches while waiting for independent existing work. Here an existing
call needs an entry that the gate has excluded. Closure must account for
that continuation dependency rather than treating every entry as fresh work.
Task-local nesting information covered direct descendants but missed delegated
work. The native controls identify that obligation without supplying a general
component switching protocol. See the
[lesson](../../../../../archive/lessons/px1-drain-nested-admission.md).
