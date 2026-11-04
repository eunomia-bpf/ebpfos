# No writable poll event did not prevent a small pipe write

Lack of pipe write readiness does not establish that a particular fresh
small write cannot progress. The native readiness test, initial merge path
and entered writer's continuation inspect different source state.

## What happened

On 2026-10-10 [0d9f17ed](https://github.com/eunomia-bpf/ebpfos/commit/0d9f17eda)
published the immediate-readiness control; [e311d4ee](https://github.com/eunomia-bpf/ebpfos/commit/e311d4ee8)
published the sleeping-consumer follow-up retained below. Their separate
analyses/CSVs identify native image #63 and complete histories, with no new
execution by this lesson review.


The [24-case native KVM prototype](../../experiments/proto/archive/process-versions/pipe-merge-poll-readiness/analysis.md)
filled four slots after waking two older writers through a ring growth.
A third writer remained asleep with its original exclusive entry/function.
All 72 immediate polls of full rings returned zero ready descriptors, but
16 fresh small writes successfully appended to the last buffer. Eight
full-page controls returned `EAGAIN`. After the older writer completed and
another read freed a slot, all 24 polls reported both file descriptions
writable. All 72 older calls returned once and 295,168 bytes matched through
24 EOFs. Raw: `results/px1-pipe-merge-poll-readiness-20261010a/`; its adjacent
32-record CSV includes exact console insertions and failed host checks.

The image is native Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GCC/G++ 13.3,
QEMU 8.2.2 four-vCPU KVM. Code stays resident; no compiled switch, migration,
verifier admission or code retirement is measured. Fresh successful calls
span 1,430–6,650 ns; scheduling and the retained watchdog preclude a bound.

## Root cause

[Linux pipe_poll](../../kernel/fs/pipe.c) reports write readiness when a
buffer slot is free. Its predicate does not inspect append space in the last
page. A fresh `anon_pipe_write` attempts a small merge before its allocation
loop; the older sleeping call has already passed that attempt. These source
paths explain the observed readiness/progress distinction. Zero-timeout poll
also sets `poll_usage`; snapshots observe zero before polling and one after.
[do_poll](../../kernel/fs/select.c) suppresses wait registration at timeout
zero, so this fixture establishes no sleeping-poll notification behavior.

## Options and trade-offs

Using a false poll mask as proof that every write must wait would discard
the measured merge path. Changing poll to report writable whenever some
small append could succeed would change Linux's observed masks. Preserving
the separate source paths and `poll_usage` state adds compiler and migration
obligations but retains the tested behavior. Actual sleeping poll consumers
need their own registration/wake control; this immediate poll is insufficient.
The eventual runtime must satisfy [Design P3/P4/P5](../../docs/design.md#safety) and
unchanged verifier rules. No performance gain or product implementation follows.

A single byte-capacity predicate would simplify a replacement runtime but
would change both observed poll masks and continuation behavior. Replaying an
entered poll as a fresh write can also change its registration and operation.
Keeping slot readiness, append progress and notification distinct costs state
and continuation handling, while retaining Linux behavior; stock admission
still has to check that compiled handling independently. The sleeping control
now supplies the measured negative notification case that the immediate poll
could not. Compare both with the free-slot positive and complete history before
assigning a runtime optimization or latency benefit.
[Sleeping-poll assessment](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md).

## Decision and rule location

[Design Safety](../../docs/design.md#safety) owns faithful execution, abstract state
and waits. Preserve native predicates, program position and poll side effects;
this prototype selects no compiler rewrite or new admission gate.

## Notice it early

Compare actual poll masks with an attempted write on the same retained
object. Observe a full-ring negative and a free-slot positive, original wait
identity and every returned byte. Keep immediate readiness separate from
registration lifetime and wake delivery. [Complete measurements](../../experiments/proto/archive/process-versions/pipe-merge-poll-readiness/measurements.csv).

## Related lessons

[Entered versus fresh writes](px1-sleeping-pipe-ring-resize.md),
[registration wake gaps](px1-wait-rebind-wakeup-gap.md),
[serial extraction](interleaved-serial-records.md).

## A real poll wait persists across a fresh merge

The [sleeping-poll follow-up](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md)
isolates one consumer without competing writers in 24 native KVM cases.
Sixteen fresh 1/7-byte appends succeed while poll retains the original
nonexclusive entry, callback and private `poll_wqueues` state, interruptible
and off CPU through 3/20 ms holds. Eight full-page controls return `EAGAIN`.
All 24 freeing reads then release one poll return with mask 260 and remove
its registration. Every one of 131,200 bytes matches through 24 EOFs.

Native write suppresses writer wakeups while the ring is full; its
`poll_usage` reader-wake behavior does not notify this writable consumer.
The entry key includes requested writable bits plus implicit error/hangup
bits; its private pointer denotes poll state containing the task rather
than the ordinary write wait's direct task pointer. Preserve these source
registration and wake semantics separately from append progress.

Raw `results/px1-pipe-poll-merge-wait-20261010a/`, the adjacent 31-record CSV
and analysis retain all samples and three exact clock-message insertions.
Read-to-poll-return spans 36,570–87,760 ns, with no latency bound or callback
count proof. A separate [user-join observation](px1-user-thread-join-kernel-exit.md)
distinguishes poll registration removal from task exit quiescence. Resident
native code supplies no compiled switching, migration or retirement result.
