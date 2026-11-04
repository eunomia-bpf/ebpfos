# Native poll retains its wait while a fresh full-ring merge progresses

## Question and setup

The [immediate polling prototype](../pipe-merge-poll-readiness/README.md)
found false writable masks despite successful small appends. This follow-up
observes an actual sleeping poll caller and its native registration, using
one otherwise private pipe without competing writers. It isolates the
notification question from which of several resource consumers wins a wake.

One native KVM guest executes 24 cases: last-buffer length 1/7/4096 bytes,
fresh request 1/7, hold 3/20 ms, repeat 0/1. A two-slot pipe contains a full
4096-byte `#` page and one B buffer. Poll runs on the original blocking
writer; D uses a distinct nonblocking open file description reopened through
`/proc/self/fd/`. The observer establishes distinct files, shared pipe and
operations, and unchanged original blocking flags.

The C++ thread invokes `poll` once, requesting `POLLOUT|POLLWRNORM` with a
2000 ms timeout. The module holds a task reference, examines the actual
`wr_wait` registration under its queue lock, and confirms the task is
interruptible and off CPU. It identifies the native poll entry through its
`poll_wqueues.polling_task` and registered file, comparing the entry,
callback and private poll-state addresses while linked. This cast uses the
fixture's closed queue: one poll caller, no other wait users or writers.
It is not a generic inspection API for arbitrary wait queues.

After D, and after the hold, the observer confirms the same sleeping
registration. The client's atomic done flag remains zero. A read of the
prefix frees one slot; the poll returns writable, its thread joins, and the
observer sees no remaining registration. Both writers close and the client
verifies the entire byte history through EOF. The observer drops its writer
reference before that drain. Its task reference retains `task_struct` for
the post-join observation; no pages are pinned, callbacks substituted, or
pipe/wait fields written. The ioctl input is static and serialized.

## What ran

Only `results/px1-pipe-poll-merge-wait-20261010a/` was created. The unchanged
[small native runner](../../runtime/rcu-function-switch/run.py) built the C module with
native Kbuild and the client with static C++17, then ran QEMU
`-enable-kvm -cpu host -smp 4 -m 512`. It read the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place; its temporary
initrd contains only the small module, client and BusyBox. No canonical IR,
BTF or image was copied; no whole-image batch ran.

The raw console identifies **Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC**, built **Sat Oct 3 23:25:12 UTC 2026**, GCC Ubuntu
**13.3.0-6ubuntu2~24.04.1**, GNU ld **2.42**. Actual host versions recorded
in `host-identities.txt.gz` are GCC/G++ 13.3.0, ld 2.42 and QEMU **8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18)**. This existing native test kernel is not
an eBPF kernel; no verifier load or compiled switch is exercised.

The guest switches to `kvm-clock` at 0.945308 s. It reports TSC instability
from inter-CPU skew at 2.630960 s, CPU0/CPU2 cycle readings at 2.633399 s,
and TSC instability from the watchdog at 2.635919 s. All notices and timing
samples remain. No later active clocksource switch, WARNING/Oops/BUG or
guest failure appears in this saved console. Build, runner and extraction
complete successfully; client/module report 24 cases and guest `PX1_EXIT=0`.

## Results

| Last buffer / action | Cases | Measured behavior |
|---|---:|---|
| B length 1/7; D writes 1/7 | 16 | D succeeds completely; poll still asleep |
| B length 4096; D writes 1/7 | 8 | D returns -1, errno 11 (`EAGAIN`); poll still asleep |
| Hold after D | 24 | Same entry/callback/private state, task interruptible and off CPU |
| Read original full page | 24 | Poll returns 1 with mask 260; registration removed |
| Close writers and drain | 24 | Exact complete history through EOF |

Before polling, `poll_usage=0`, no writer wait entries, two occupied slots,
`head=2, tail=0`. Poll sets `poll_usage=1` and adds one nonexclusive entry.
Its key is 284: requested writable bits 260 plus implicit error/hangup bits
8/16. Its private state identifies the actual poll task, not a direct task
pointer as in the ordinary write wait. `triggered=0` in every parked,
fresh and held observation. Both fresh and held voluntary-context-switch
deltas from parked are zero in all 24 cases. These are sampled source fields,
not callback invocation counts or proof that no unobserved transient exists.

D appends 64 bytes across 16 successes without changing head/tail or slot
count. The read leaves `head=2, tail=1`, one B(+D) buffer with flags 16,
offset zero and reference count one. All five snapshots retain the buffer
range, flags, references and first-byte tag. All 24 polls enter and return
once; none time out or fail. The byte history is exactly 4096 `#` bytes,
the requested B bytes and D on success: 131,200 bytes, 24 EOFs, zero errors.

Elapsed samples, minimum / median / maximum in ns:

| Interval | Samples | Minimum | Median | Maximum |
|---|---:|---:|---:|---:|
| Fresh successful write | 16 | 1,590 | 2,280 | 5,300 |
| Fresh rejected write | 8 | 1,760 | 2,060 | 2,390 |
| Poll call with 3 ms hold | 12 | 3,272,200 | 3,324,865 | 3,565,780 |
| Poll call with 20 ms hold | 12 | 20,276,340 | 20,327,255 | 20,415,100 |
| Freeing read | 24 | 17,910 | 25,250 | 96,330 |
| Read start to poll return | 24 | 36,570 | 50,840 | 87,760 |

The poll duration includes deliberate delay and observer work. Read-to-return
includes native syscall, clocks and scheduling. The clock notices are retained;
these samples provide neither a latency bound nor compiled-runtime costs.

## Separate post-join observation

The snapshot after C++ thread join samples the retained task as follows:

| Sampled state / on_cpu | Cases | Case indices |
|---|---:|---|
| 128 (`TASK_DEAD`) / 0 | 20 | All others |
| 128 / 1 | 3 | 7, 20, 22 |
| 0 / 1 | 1 | 15 |

The poll call has returned and every registration is absent. A C++ user
thread join does not by itself establish completion of the native kernel
exit path. Source [exit_mm_release/mm_release](../../../../../kernel/kernel/fork.c)
clears and futex-wakes `clear_child_tid` before the remainder of
[do_exit](../../../../../kernel/kernel/exit.c) and its final `do_task_dead`.
This source ordering explains why a user completion boundary can precede
the final kernel exit boundary; this fixture does not trace the join library's
exact wake or the task's program counter.

`state` and `on_cpu` are separate `READ_ONCE` samples, taken before the rest
of that snapshot and not frozen together. An `on_cpu=1` reading is not an
instruction trace; an `on_cpu=0` reading alone is not a retirement proof.
No inference follows that the already returned pipe poll method is still
executing. The distinct [user-join lesson](../../../../../archive/lessons/px1-user-thread-join-kernel-exit.md)
records this newly observed boundary without changing the passing poll oracle.

## Complete evidence and extraction

[measurements.csv](measurements.csv) contains **31 records, 212 union
columns, 22,347 bytes**: 24 cases with all 190 unique source fields and
derived intervals/counters; three exact inserted clock-message fragments;
client, module and derived totals; one post-join summary. The extractor
validates the complete Cartesian inputs, five buffer/wait observations,
actual call result/mask/counts, partial time ordering, atomic completion
checks and complete byte history. It allows poll return during the freeing
read; it does not incorrectly order return after the read's end.

Before extraction, inspection identified three exact insertions in case 6:

- `[    2.630960] clocksource: Marking clocksource tsc unstable due to inter CPU skew\r\n`, between `fresh_buff` and `er1_tag=66`.
- `[    2.633399] clocksource: CPU0      11335555697 < CPU2      11335555829 (cycles)\r\n`, between `held_` and `ring_size=2`.
- `[    2.635919] tsc: Marking TSC unstable due to clocksource watchdog\r\n`, between `held` and `_max_usage=2`.

The extractor removes each observed fragment exactly once in its parsing
copy, with checked case/neighbor text, before checking all 190 fields.
Full fragments including CRLF are JSON-encoded in separate CSV records.
Raw is unchanged; no broad filter or invented value is used. Neither guest
code nor the guest was rerun; the final extractor adds only a derived
post-join summary from the same already retained case observations.

The only raw directory retains six gzip files, **25,666 bytes**: build,
commands, console, host versions, runner output and line-filtered summary.
The complete console is authoritative for interrupted records; summary
alone omits their continuation. Duplicate uncompressed commands/summary and
the temporary runner output are removed only after the analysis and CSV
are pushed. Compressed raw remains retained.

## What it teaches and limits

[Native anon_pipe_write](../../../../../kernel/fs/pipe.c) can complete through its
initial small-merge path while the ring remains full. Its exit suppresses
writer wakeups on full rings; `poll_usage` can still cause a reader wake.
[pipe_poll](../../../../../kernel/fs/pipe.c) tests slot availability, and
[do_poll](../../../../../kernel/fs/select.c) retains its registration until call
return. These source paths explain the measured sleeping writer-poll behavior.
Preserve the readiness predicate, registration state, native wake keys and
continuation when compiling or migrating waits under [Design P3/P4/P5](../../../../../docs/design.md#safety).

This is a native resident-code control, with one poll consumer and no
competing writer. It implements no product rule, BTF migration, replacement,
RCU barrier, signal restart or entry replay; it proves neither notification
fairness nor code retirement nor exhaustive concurrency safety. Next, compare
user thread join with observing native final task exit and an RCU grace period.
