# One timer registration left three active callbacks

The [native KVM prototype](../../experiments/proto/posix-timer-periodic-callbacks/README.md)
and [analysis](../../experiments/proto/posix-timer-periodic-callbacks/analysis.md)
cite [retained raw output](../../results/px1-posix-timer-periodic-callbacks-20261010a/)
and adjacent extracts for [24 cases](../../experiments/proto/posix-timer-periodic-callbacks/measurements.csv)
and [60 callbacks](../../experiments/proto/posix-timer-periodic-callbacks/callbacks.csv).
Four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 and static glibc 2.39
ran this C++17 diagnostic; there is no eBPF execution claim.

## Observation

Each of 18 periodic timer cases had three distinct callback threads
confirmed sleeping at their exact futex address before deletion or
disarming. All three remained blocked after the stop action and a deliberate
5 ms hold. In six staged cases, releasing and observing the exit of one
callback left the other two blocked during another 5 ms hold. All 60
observed callbacks, including six one-shot controls, retained their original
version marker and payload tag, completed and exited. All 24 timers were
successfully deleted.

Periodic deletion took 2.020–10.630 us including clocks; the deliberately
held callbacks' last task exits were observed 5.422–11.051 ms after action
return. These intervals include coordination and scheduling, not retirement
bounds. Three callbacks was the chosen stopping point, not a Linux limit
or a count of all underlying timer expiries.

## What it teaches

Registration ownership and invocation ownership have different counts.
Undoing one registration does not drain its three running calls. Observing
the first completion does not establish that the other frames have released
the old entry and payload. A runtime must account for every such active
user before retirement. Waiting for them preserves this measured behavior
but retains the old state while they sleep; cancellation or restart requires
separate reasoning about Linux behavior.

This extends the [one-shot callback lifetime lesson](px1-posix-timer-running-callback.md)
with actual overlapping invocations, under the existing
[effect retirement obligation](effect-ledger-retirement.md).
[Design P4/P5 and Safety](../design.md) own the rule. No product mechanism
or LS-owned index was changed.

No invocation entered after stop return in this bounded run, including a
final 50 ms observation window. That is not a proof that no later dispatch
can occur: all case state stayed allocated until process exit and all code
stayed mapped. glibc helper threads were not counted as callbacks or claimed
retired. The experiment does not test rearming, BTF migration, kernel timer
callbacks, sleeping-call restart or actual reclamation.
