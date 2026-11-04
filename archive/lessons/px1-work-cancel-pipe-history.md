# Cancelling pending work does not erase an earlier completed effect

## What happened

The [native prototype](../../experiments/proto/archive/performance/work-cancel-pipe-history/README.md)
ran 128 KVM cases on 2026-10-10. Its
[analysis](../../experiments/proto/archive/performance/work-cancel-pipe-history/analysis.md) and
adjacent [CSV](../../experiments/proto/archive/performance/work-cancel-pipe-history/measurements.csv)
cite retained compressed raw under
`results/px1-work-cancel-pipe-history-20261010a/`.

After a work item had written its full pipe payload and returned, the fixture
queued a retry of that same logical request behind an ordered-queue blocker.
`cancel_work_sync` removed the pending retry and returned true. A controller
that retried on that Boolean wrote the payload again in all 16 such cases.
All final statuses/results were correct, while actual pipe readers received
two copies. A matched retained-result control kept one copy in all 16 cases.
Across all 128 cases the receiver observed 64 duplicate bytes.

## Root cause

The [Linux workqueue implementation](../../kernel/kernel/workqueue.c)
removes pending work and separately joins an entered body. The returned
Boolean describes whether work was pending. It contains no history of
earlier completed invocations and does not undo their pipe output. The same
work object can represent a later retry while the request's original effect
has already completed. Confusing pending-invocation cancellation with
request-level nonexecution causes repeated externally visible output.

## Options and trade-offs

The [2026-10-10 published control](https://github.com/eunomia-bpf/ebpfos/commit/0d7dc35ee040fc1501552444af3fcb1428008a25)
compares two policies on the same native work and pipe operations. A Boolean-only
controller uses little request state but loses Linux's already completed
effect history. Retaining progress across requeue costs state and migration
effort and prevents this measured repeat. An effect ledger could record the
completed write, but a claimed inverse would also have to address what a real
pipe reader already consumed; that rollback control was not run here. This
last alternative is a design obligation, not an implemented deduplication rule.
Stock verifier admission cannot recover logical request history from a
cancellation Boolean. No policy's compiled execution cost was measured;
the native intervals below include intentional holds and scheduling.

The cancellation Boolean is enough to decide whether the pending invocation
was removed; treating it as permission to replay a whole request is cheaper
but loses completed history. Retaining the known write result prevents the
measured repeat and requires request progress to survive requeue or migration.
This fixture had full writes, one request and no racing enqueue. It supplies
no general deduplication or rollback method for partial I/O, concurrent
callers or unrecorded effects.

## Decision and rule location

Under [design P4/P5/P6](../../docs/design.md), joining old callbacks and preserving
request progress are separate runtime obligations. A successful pending-work
cancellation cannot establish that the logical request has produced no
output. This experiment adds no product rule implementation or verifier change.

All 64 running cancellations returned false and stayed blocked until the
held body finished, including the 32 cases where the pipe write was already
complete but the result had not been reported. Observed native calls took
3.27108–3.58601 ms or 20.38816–20.74891 ms through configured 3/20 ms holds;
pending cancellation took 0.52–3.62 us. Clocks, handoffs and scheduling are
included. The guest logged a watchdog read timeout, retained in raw and the
CSV reassembly record. These timings establish no general switching bound.
Callbacks and storage remained resident; no actual component replacement,
unmapping, BTF migration or compiled eBPF was tested.

## Notice it early

Test cancellation before entry, before the effect, after the effect but
before reporting, and after a completed invocation has been requeued as a
retry. Inspect the complete actual pipe stream through EOF alongside pending
state, entered bodies and retained progress. Join real callback returns;
an instrumented finished counter alone does not retire the frame. A correct
final result does not establish that the request executed only once.

## Related lessons

[Pending versus running cancellation](px1-mapping-running-work.md),
[a completion retry repeats completed output](px1-completion-retry-pipe-effect.md),
[work enqueue is not a logical request count](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request),
[partial-effect entry replay](px1-entry-restart-partial-effects.md),
[running body and pending successor](px1-running-work-pending-successor.md),
[serial row interleaving](interleaved-serial-records.md).

## Running prefix and timer-created successor, 2026-10-11

The [consumed-prefix control](../../experiments/proto/archive/runtime/work-prefix-cancel/README.md)
adds 24 native KVM cases with a still-running invocation. A real pipe holds
A/B/C/D chunks of 1/7/64 bytes. Work reads A, sleeps, and a timer queues
its successor. Cancelling that successor removes twelve pending invocations
but waits for the entered body to read B. The client still reads exact C/D
through EOF. Flush executes twelve successors and consumes C/D instead.
Both drain APIs return true; neither restores the consumed A. All 2,304 input
bytes are accounted for by 1,728 native-consumed and 576 residual bytes.

The [analysis](../../experiments/proto/archive/runtime/work-prefix-cancel/analysis.md) and
[35-record CSV](../../experiments/proto/archive/runtime/work-prefix-cancel/measurements.csv)
cover `results/px1-work-prefix-cancel-20261010a/` (interrupted host attempt)
and `results/px1-work-prefix-cancel-20261011b/` (successful KVM and parsing
repair). Native drain intervals 3.285–20.749 ms include deliberate holds.
The first call's completed prefix and remaining source operation survive
cancellation independently of its pending successor. Preserving this history
costs retained progress; flushing also preserves the successor's effects,
while cancellation skips them only under the source shutdown contract.
This recurs within design P4/P5, without a general rollback/replay policy,
compiled execution, code retirement or verifier admission.
