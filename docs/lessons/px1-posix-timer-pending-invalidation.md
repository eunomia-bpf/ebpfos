# Timer removal left readiness until obsolete notification dequeue

Successful removal of a Linux timer registration need not immediately erase queued readiness. Deliverability, queue-held references and poll readiness are distinct states; inferring retirement or a readable event from any one of them can change source behavior.

## What happened

On 2026-10-10 [47979988](https://github.com/eunomia-bpf/ebpfos/commit/47979988) recorded this completed control; this lane did not rerun it.

The [native KVM analysis](../../experiments/proto/archive/runtime/posix-timer-pending/analysis.md)
and adjacent [36-row CSV](../../experiments/proto/archive/runtime/posix-timer-pending/measurements.csv)
record [the retained raw run](../../results/px1-posix-timer-pending-20261010a/).
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran four vCPUs; GCC 13.3.0
compiled the C++ diagnostic. These are POSIX timer signal observations,
not compiled-component execution.

Both candidate and reference one-shot timers were confirmed pending while
their real-time signals stayed blocked. Deleting or disarming the candidate
suppressed every old notification in the measured cases. Nevertheless its
pending bit and signalfd poll readiness remained immediately after the action.
With no other event, `sigtimedwait` and nonblocking signalfd subsequently
returned `EAGAIN`, cleared readiness and delivered no record. There was no
competing consumer that could explain the empty read.

An unrelated `sigqueue` notification on the same signal survived deletion
with its own integer payload and `SI_QUEUE` origin in all six cases. A new
timer on that signal delivered its new payload with `SI_TIMER` in all six
replacement cases. All 36 untouched references delivered their original
timer payload. Final checks found no notifications; 78 timers were deleted
and all descriptors closed.

## Root cause

The inspected [timer source](../../kernel/kernel/time/posix-timers.c)
invalidates a queued notification's sequence at deletion or setting/disarming.
The [dequeue path](../../kernel/kernel/signal.c) later rejects that obsolete
notification, drops its queue-held reference and searches again. Meanwhile
[signalfd poll](../../kernel/fs/signalfd.c) observes pending bits. Thus
registration removal, readiness, deliverability and lifetime are different
states. Physical allocation lifetimes were not traced; the source's queued
reference explains the deferred handling without proving reclamation timing.

## Options and trade-offs

Using Linux's own deletion/disarm behavior retained the observed invalidation.
Treating poll readiness as proof of an event would mishandle the empty read.
Delivering a copied old record after deletion would change this measured
behavior; flushing everything with the same signal number would also lose
independent notifications. A component effect ledger must preserve these
source semantics rather than infer completion of all effects from successful
unregistration. This does not demonstrate a generic inverse or a switching
protocol.

Retaining Linux's sequence invalidation and dequeue behavior costs more state tracking than clearing a registration flag, but preserves independent same-signal notifications and delayed stale-record removal. Eagerly draining can add work and requires coordinating all legitimate consumers; it cannot be inferred from this no-competing-consumer fixture. Copying old events or flushing by signal number changes the measured semantics. This native control supplies no stock BPF acceptance, code-size or compiled-runtime performance result.

## Decision and rule location

[Design P4/P5 and Safety](../design.md) own faithful behavior and effect
retirement; no product switching rule was added. The test uses integer
payloads, not code addresses or freed pointers. No asynchronous handler,
`SIGEV_THREAD` callback, periodic timer, BTF migration, eBPF admission or
memory retirement was tested.

Delete actions and clocks took 0.630–5.200 us; signalfd stale-event reads
1.360–6.210 us. All timing outliers remain; these are not retirement bounds.
Three precisely recorded serial insertions required parsing-view repairs;
raw output is unchanged. That repeats the
[existing attribution lesson](interleaved-serial-records.md), not a new verdict.

## Notice it early

Confirm pending state before removal, inspect readiness immediately after it, then attempt dequeue with no competing consumer. Include an unrelated same-signal payload and a newly created timer, so indiscriminate flushing cannot appear correct. Track source queue-held references separately from physical reclamation, which this fixture did not trace.

## Related lessons

[Effect retirement](effect-ledger-retirement.md), [periodic expiry counts](px1-periodic-expiry-count.md), [unread timer counts](px1-timer-disarm-unread-count.md), [publication versus retirement](px1-rcu-publication-retirement.md), [guest output attribution](interleaved-serial-records.md).
