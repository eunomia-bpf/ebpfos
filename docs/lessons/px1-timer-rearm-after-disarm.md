# Disarming a timer left its running callback able to rearm

The [native KVM prototype](../../experiments/proto/posix-timer-rearm-stop/README.md),
[analysis](../../experiments/proto/posix-timer-rearm-stop/analysis.md) and adjacent
[30-row CSV](../../experiments/proto/posix-timer-rearm-stop/measurements.csv)
cite [retained compressed raw evidence](../../results/px1-posix-timer-rearm-stop-20261010a/).
Four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 and static glibc 2.39
ran the C++17 diagnostic. This is a user-space POSIX timer observation,
not compiled kernel execution or a product fix.

## Observation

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

## What it teaches

An effect inverse must account for active producers, not only the currently
armed effect. An empty timer state query can become obsolete when a sleeping
call resumes. A flag checked before that wait does not stop a later rearm;
the permission check and effect publication need an ordering with removal.
Draining first preserves the existing producer's behavior but retains its
state while it sleeps. Serialization closes this tested rearm path but can
make removal wait behind a sleeping mutex owner. Other producers and lock
dependencies remain separate obligations.

This extends [callback multiplicity](px1-periodic-callback-multiplicity.md)
under the existing [effect retirement obligation](effect-ledger-retirement.md).
[Design P4/P5 and Safety](../design.md) own the rule. No product path or
LS-owned index was changed.

Disarming is the tested stop action; final deletion occurs after the rearming
call has exited. No deleted glibc timer handle is reused. No second callback
was observed in the positive controls' 250 ms windows, which is not proof
of absence of every later dispatch. All case state stayed allocated through
process exit and executable text stayed mapped. Kernel timer shutdown,
migration, callback cancellation, restart and actual reclamation were not
tested.
