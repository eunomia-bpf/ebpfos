# Native cancellation result versus complete pipe history

On 2026-10-10 the first build and four-vCPU KVM run completed 128 cases using
the existing test kernel and the unchanged
[small native runner](../../runtime/rcu-function-switch/run.py). Raw output is retained
under `results/px1-work-cancel-pipe-history-20261010a/`. The adjacent
[measurements.csv](measurements.csv), 31,916 bytes, contains 128 case records,
the client and module verdicts, independently extracted totals and one
console-reassembly record. The module is native C and the client is C++;
no product file, kernel source or verifier was changed.

## Setup and observed phases

Each case creates a fresh actual Linux pipe and ordered workqueue. The module
holds the writer file with `fget`, uses `kernel_write` with a null position,
and releases that reference after cancellation, callback joins and queue
destruction. The client keeps the reader open, closes its writer after the
ioctl returns, then reads the complete stream through EOF. Maximum output is
14 bytes; no full-pipe blocking, EPIPE or partial write occurred.

The four phases are arranged with native completions:

| Phase | State when cancellation begins | Snapshot while the configured gate remains closed | Cancellation return |
|---|---|---|---|
| 0 | First invocation pending behind a queue blocker | No entry, write or completion report | true, already returned |
| 1 | Body entered, held before its pipe write | One entry, no write, status −EINPROGRESS | false, still waiting |
| 2 | Body wrote its whole payload, held before reporting success | One entry and write, result −1, status −EINPROGRESS | false, still waiting |
| 3 | First invocation fully joined; the same request was queued again behind the blocker | One completed entry and write, retained success/result | true, already returned |

Phase 3's second queue operation is deliberately a retry of the same logical
request, with the same payload and work object. It is not a distinct intended
write. The first invocation is joined with actual `flush_work` before that
retry is queued. Its retained result is not cleared on requeue. This makes
the work item's pending state and the request's completed effect separately
observable. No concurrent producer requeues during cancellation.

For phases 1 and 2, the canceller is observed `TASK_UNINTERRUPTIBLE` and off CPU
inside `cancel_work_sync` before the configured 3 or 20 ms hold starts. Both
snapshots retain `cancel_done=0`. The gate is then released, cancellation
finishes and the kernel thread is joined. For phases 0 and 3, cancellation
finishes while the unrelated ordered-queue blocker remains held; the blocker
is kept held for the same configured interval before release. This interval
is outside their measured cancellation call. After cancellation, every target
has zero pending and busy flags. Instrumented finished counts do not stand
in for a callback return; native cancellation/flush supply the joins.

## Complete output distinguishes the retry rules

Rule 0 retries only when `cancel_work_sync` returns true. Rule 1 retries only
when the retained original write result remains −1 after the join. Either
retry calls the same native pipe operation synchronously. Two lengths, two
byte values, two holds and two repeats supply 16 cases per phase/rule.

| Phase | Rule | Cases | True cancellation returns | Retries | Two-copy pipe histories | Received bytes |
|---|---|---:|---:|---:|---:|---:|
| Pending first invocation | Boolean | 16 | 16 | 16 | 0 | 64 |
| Pending first invocation | Retained result | 16 | 16 | 16 | 0 | 64 |
| Running before write | Boolean | 16 | 0 | 0 | 0 | 64 |
| Running before write | Retained result | 16 | 0 | 0 | 0 | 64 |
| Running after write | Boolean | 16 | 0 | 0 | 0 | 64 |
| Running after write | Retained result | 16 | 0 | 0 | 0 | 64 |
| Completed first write, pending retry | Boolean | 16 | 16 | 16 | 16 | 128 |
| Completed first write, pending retry | Retained result | 16 | 16 | 0 | 0 | 64 |

The Boolean-only rule behaves correctly for the pending first invocation:
cancellation prevents its effect and the explicit retry supplies one copy.
For both running phases, cancellation joins the body and it produces one
copy without retry. In phase 2 the pipe effect already exists despite the
in-progress result snapshot; cancellation does not undo it.

Phase 3 exposes the lost distinction. Cancellation removes the pending retry,
returns true, and the Boolean-only rule performs yet another write. All 16
receivers see two identical copies. Retaining the earlier result prevents
this repeat in all 16 matched controls. All 128 final statuses are zero and
results equal the requested length, so final fields alone conceal the error.
Original callbacks wrote 384 bytes; explicit retries wrote 192; receivers
read 576 versus 512 for one copy per case. All 64 duplicate bytes occur in
the 16 phase-3 Boolean cases. CSV controls match phase, length, byte, hold and
repeat, and preserve both the received hexadecimal string and control string.

## Measured cancellation intervals

Times use guest `ktime_get_ns` around the native cancellation call:

| Phase | Configured hold | Observed cancellation range |
|---|---:|---:|
| Pending first invocation | 3 ms | 0.91–2.77 us |
| Pending first invocation | 20 ms | 0.86–3.42 us |
| Running before write | 3 ms | 3.27875–3.58601 ms |
| Running before write | 20 ms | 20.43345–20.69703 ms |
| Running after write | 3 ms | 3.27108–3.40891 ms |
| Running after write | 20 ms | 20.38816–20.74891 ms |
| Completed first write, pending retry | 3 ms | 0.55–3.62 us |
| Completed first write, pending retry | 20 ms | 0.52–3.04 us |

Running intervals include polling handoff, the configured hold, scheduling,
and callback completion. They show that an already completed pipe effect
does not release the still-entered callback. These are fixture observations,
not bounds or a compiled replacement cost. Original native writes took
1.93–158.82 us overall; the duplicate phase-3 writes took 1.40–7.89 us. Fresh
pipe allocation and later writes into an existing buffer differ; these are
not comparable operation-cost baselines. The first phase-0 retry took
103.89 us and remains in the CSV.

## Evidence and limits

The boot banner identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Tools were GCC/G++ 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). The guest switched to `kvm-clock` at
1.102011 s, loaded an out-of-tree module, and logged a CPU 3 watchdog read
timeout at 3.120064 s. No later clock switch, WARNING, Oops or kernel BUG
was recorded. No latency bound follows from this clock/scheduling sample.

The watchdog message split row 19 between `cancel_ns=` and its recorded value
`1070`. The initial host extraction rejected the incomplete line. Inspection
found its full suffix, including every later field. The extractor removes
only this exact insertion from its parsing view and stores its original
fragment/index in the CSV. No numeric data was inferred or supplied; the raw
console remains untouched. This uses the existing
[serial-interleaving lesson](../../../../../archive/lessons/interleaved-serial-records.md).

Raw consists of `build.log.gz`, `console.log.gz`, `commands.json.gz`,
`summary.txt.gz` and `compiler-qemu.txt.gz`, totaling 25,647 bytes. Commands and
summary were compressed losslessly after the run. Raw is retained; this
analysis and its adjacent extract are published before any raw deletion.

The [native workqueue implementation](../../../../../kernel/kernel/workqueue.c)
separates grabbing/removing pending work from joining an execution. Its
documented Boolean describes pending work, not all past invocations or pipe
history. This extends [pending/running cancellation](../../process-versions/mapping-running-work/README.md)
and [completion-triggered duplicate output](../../runtime/completion-retry-pipe-effect/README.md)
by exercising actual cancellation after an OS effect and after a prior fully
joined invocation. The fixture's intentionally chosen retry rule is not Linux
automatic retry. Retained progress is sufficient only for these full-write,
single-request cases. Partial I/O, signals, reader consumption before the join,
rollback, racing enqueues, BTF migration, expired pointers, code retirement,
eBPF compilation and stock verifier admission remain untested. No whole-image
batch ran. The new [lesson](../../../../../archive/lessons/px1-work-cancel-pipe-history.md)
belongs to design P4/P5/P6; it adds no product policy or gate.
