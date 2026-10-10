# Deleting a POSIX timer did not drain its running callback

The [native KVM prototype](../../experiments/proto/posix-timer-running-callback/README.md),
[analysis](../../experiments/proto/posix-timer-running-callback/analysis.md)
and adjacent [32-row CSV](../../experiments/proto/posix-timer-running-callback/measurements.csv)
cite the retained [compressed raw run](../../results/px1-posix-timer-running-callback-20261010a/).
Four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran a native C++17
probe linked with glibc 2.39. This is a user callback observation, not a
kernel callback or compiled eBPF component.

## Observation

Each timer callback had entered and was confirmed asleep at its exact
private futex address before deletion or disarming. All 24 running old
callbacks survived that action, stayed blocked during a deliberately
imposed 5 ms hold, and resumed with their original entry version and payload
tag. All eight replacement callbacks entered, completed and exited before
the old callback was released. The old callback observed default version 2
after the switch but still ran its registered version 1 entry.

Deleting a timer with its old callback blocked took 1.520–6.630 us including
clocks. Observed old task exit came 5.289–7.011 ms later, including the
deliberate hold and replacement work. These are measured intervals, not
retirement bounds. All 40 callback invocations and 40 successful timer
deletions were accounted for. The payloads stayed live until the callbacks'
specific task IDs disappeared; publication of a body-completion flag alone
was not treated as thread exit. Internal glibc helper threads were not
included in those counts.

## What it teaches

Undoing the registration prevents reliance on that registration going
forward; it does not establish that an already-entered call has released
the old function, payload and sleeping frame. Retiring those after the
delete return would leave the measured old invocation accessing retired
state. Waiting for entered calls preserves this behavior but allows a
sleeping callback to keep the old state alive. Rebinding the default affects
new registrations without changing the captured old invocation. Restarting
or cancelling the old call needs separate Linux behavior reasoning; neither
was tested here.

This is distinct from [obsolete pending timer signals](px1-posix-timer-pending-invalidation.md),
which were suppressed on dequeue. It is a concrete native example of the
existing [effect retirement obligation](effect-ledger-retirement.md), not a
new product mechanism or a proposed native route. [Design P4/P5 and Safety](../design.md)
own the rule. No executable text or payload was reclaimed, no periodic timer
was used, and no BTF migration or whole-call proof was attempted.
