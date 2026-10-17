# Disarming a timer left its running callback able to rearm

Removing a timer's present expiry does not prevent an already active callback from publishing another one. A stop flag checked before a sleep also leaves a rearm interval unless its check and publication are ordered with removal.

## What happened

On 2026-10-10 [740315bd](https://github.com/eunomia-bpf/ebpfos/commit/740315bd), the [native KVM prototype](../../experiments/proto/archive/runtime/posix-timer-rearm-stop/README.md),
[analysis](../../experiments/proto/archive/runtime/posix-timer-rearm-stop/analysis.md) and adjacent
[30-row CSV](../../experiments/proto/archive/runtime/posix-timer-rearm-stop/measurements.csv)
cite [retained compressed raw evidence](../../results/px1-posix-timer-rearm-stop-20261010a/).
Four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 and static glibc 2.39
ran the C++17 diagnostic. This is a user-space POSIX timer observation,
not compiled kernel execution or a product fix.

Disarming with a zero expiry reported success and zero remaining time.
Nevertheless a callback already asleep before its rearm resumed and armed
that same timer for 200 ms in all six cases. Each delivered another callback.
A stop flag also failed in all six cases when the callback had passed its
permission check before sleeping: it later observed the published stop but
still used its saved permission to rearm. Atomics avoided a language data
race without closing this authorization interval.

Draining the callback before disarming left zero remaining time and no
second callback observed in six cases. Serializing the callback's check
and rearm with the remover's flag publication and disarm did the same in
both six-case acquisition orders. In the callback-first control, the remover
was actually confirmed asleep on the callback-held mutex. Its lock wait
was 5.428–7.206 ms, including a deliberate 5 ms hold. Uncontended stop
actions took 0.900–2.320 us including clocks. These are measured costs,
not retirement bounds. All 42 observed callback invocations retained their
payload tags, completed and exited; all 30 timers were finally deleted.

## Root cause

An effect inverse must account for active producers, not only the currently
armed effect. An empty timer state query can become obsolete when a sleeping
call resumes. A flag checked before that wait does not stop a later rearm;
the permission check and effect publication need an ordering with removal.

## Options and trade-offs

Draining first preserves the existing producer's behavior but retains its
state while it sleeps. Serialization closes this tested rearm path but can
make removal wait behind a sleeping mutex owner. Other producers and lock
dependencies remain separate obligations.

This extends [callback multiplicity](px1-periodic-callback-multiplicity.md)
under the existing [effect retirement obligation](effect-ledger-retirement.md).
[Design P4/P5 and Safety](../design.md) own the rule. No product implementation was changed.

Disarming is the tested stop action; final deletion occurs after the rearming
call has exited. No deleted glibc timer handle is reused. No second callback
was observed in the positive controls' 250 ms windows, which is not proof
of absence of every later dispatch. All case state stayed allocated through
process exit and executable text stayed mapped. Kernel timer shutdown,
migration, callback cancellation, restart and actual reclamation were not
tested.

Disarming alone preserves Linux timer reuse but cannot close this future producer. Serialization adds a mutex/order obligation and measured waiting; draining retains state until old execution finishes. Ignoring a legitimate old rearm without changing the contract would alter source semantics. These native diagnostics fit the design's ledger/quiescence obligations, establish no stock admission and measure no compiled switching overhead.

## Decision and rule location

[Design Safety/P5](../design.md) owns effect reversal, whole-call versions and quiescence; [AGENTS.md](../../AGENTS.md) owns bounded execution claims. The prototype keeps native disarm, drain and serialized orders separate. A compiled runtime must preserve the source timer API and close producers under its switching protocol; no product mechanism was installed by this control.

## Notice it early

Suspend a callback between permission acquisition and rearm, then remove the effect and release it. Inspect actual remaining time and delivered callbacks, not just stop return or flag visibility. Keep executable text/payload alive until every active producer has completed, and distinguish imposed waits from retirement bounds.

## Related lessons

[Running callbacks](px1-posix-timer-running-callback.md), [callback multiplicity](px1-periodic-callback-multiplicity.md), [kernel shutdown](px1-kernel-timer-drain-and-shutdown.md), [effect retirement](effect-ledger-retirement.md).
