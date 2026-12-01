# A zero-return wake callback can leave a pending event in the entry

Native `woken_wake_function` sets `WQ_FLAG_WOKEN` before it attempts to wake
the task. A callback return of zero does not mean the wait entry is unchanged.
Moving the callback and task pointer into a newly initialized entry can discard
that pending notification.

## What happened

On 2026-10-10, [c323d955](https://github.com/eunomia-bpf/ebpfos/commit/c323d9559f0b67e12d2a6ec3792d44b1881aae24)
published the corrected native control and retained the failed first attempt.

The [prototype](../../experiments/proto/archive/runtime/wait-transfer-pending-wake/README.md)
parks a kernel thread on an unrelated uninterruptible completion before it
enters `wait_woken`. An interruptible-mode notification reaches the original
wait entry without waking that unrelated sleep. All 24 actual native callback
returns were zero and all 24 entries acquired flags=2. Transfer then either
keeps or clears this bit while retaining the same callback and task pointer.

In corrected KVM `results/px1-wait-transfer-pending-wake-20261010b/`, all eight
clear-flags transfers lost the recorded event and expired after
20.582570–20.940780 or 60.627780–60.750350 ms. Eight unchanged entries and eight
flag-preserving transfers returned the full original timeout without sleeping.
All 24 no-event controls expired; all 48 waits cleared their active flags and
both queues were empty after joins. [Analysis and adjacent CSV](../../experiments/proto/archive/runtime/wait-transfer-pending-wake/analysis.md)
retain all 48 cases and the failed first run's verdict (51 records, 9,688 bytes).
Locked transfers measured 70–260 ns excluding initialization and handoffs;
this is no ordinary-call performance claim.

## Root cause

[Native wait source](../../kernel/kernel/sched/wait.c) checks the flag before
scheduling and clears it afterward. Here the bit carries a notification
between callback execution and the later wait. Preserving entry addresses,
task identity or executable callback identity does not preserve that state.
Earlier [exclusive-flag](px1-exclusive-wait-flags.md) and
[queue-order](px1-exclusive-wait-order.md) controls cover different parts of
wait behavior. Layout descriptions expose fields, but do not explain which
pending states can be discarded or regenerated.

[Design](../../docs/design.md) owns faithful component replacement and retained state;
this diagnostic adds no product protocol. Copying the bit in this gated,
one-event fixture preserves the observed behavior. Arbitrary flag copying,
concurrent wakers, a frame already asleep inside `wait_woken`, predicate-based
recovery, code retirement and compiled eBPF remain untested. A wake bit is also
not a counted event store; native completion tokens need separate study.

## Diagnostic trap retained

The first run, `results/px1-wait-transfer-pending-wake-20261010a/`, returned
`PX1_EXIT=22` before producing rows because its cleanup check assumed native
`remove_wait_queue` restored the removed node's self-links. That helper uses
`list_del`. This repeats the [existing detached-entry lesson](detached-wait-membership.md).
The repair checks authoritative queue heads and labels node contents separately;
failed source and both compressed consoles remain retained. There was no
pending-event result in that first run.

## Options and trade-offs

Reinitializing an entry's flags is simple but loses all eight recorded pending
events despite equal callback/task pointers. Copying the pending bit preserves
the sixteen positive controls in this gated sequence at small state-transfer
effort; arbitrary flags and concurrent wakers require their actual protocols.
Rechecking a readiness predicate may recover a hint for some source waits but
is not this event protocol and was not tested. Retaining the old entry avoids
migration but can pin its storage/version. [Design P4/Safety](../../docs/design.md)
requires source behavior and abstract-state preservation before retirement.
These options change no verifier budget; compiled migration, stock admission
and ordinary-call cost are unmeasured.

## Decision and rule location

The report retains `WQ_FLAG_WOKEN` as observable pending state in this native
one-event sequence. Its field is consumed by the actual Linux `wait_woken`
source linked above. No generic copy-all-flags rule or product switch protocol
is installed. [Design](../../docs/design.md) owns faithful waits, restart points and
migration; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the distinct failed/corrected evidence.

## Notice it early

Deliver the notification before the waiting routine executes, record the
callback's actual return and entry flags, and keep a no-notification control.
Observe both the later wait's returned timeout and its flags after consumption.
The event can outlive a failed task-state wake attempt; inspecting pointers or
callback success alone misses it.

## Related lessons

[Detached wait membership](detached-wait-membership.md),
[exclusive flags](px1-exclusive-wait-flags.md),
[queue order](px1-exclusive-wait-order.md),
[consumed completion tokens](px1-completion-token-second-wait.md).
