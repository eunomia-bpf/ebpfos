# One timer registration left three active callbacks

Registration count and active invocation count are different lifetime facts. A periodic registration can leave several old callback frames asleep after its removal; draining one frame does not establish that the remaining users have released old state.

## What happened

On 2026-10-10 [eaf442fc](https://github.com/eunomia-bpf/ebpfos/commit/eaf442fc) recorded the periodic overlap and staged-release control below. This workstream did not rerun it.

The [native KVM prototype](../../experiments/proto/archive/runtime/posix-timer-periodic-callbacks/README.md)
and [analysis](../../experiments/proto/archive/runtime/posix-timer-periodic-callbacks/analysis.md)
cite [retained raw output](../../results/px1-posix-timer-periodic-callbacks-20261010a/)
and adjacent extracts for [24 cases](../../experiments/proto/archive/runtime/posix-timer-periodic-callbacks/measurements.csv)
and [60 callbacks](../../experiments/proto/archive/runtime/posix-timer-periodic-callbacks/callbacks.csv).
Four-vCPU Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 and static glibc 2.39
ran this C++17 diagnostic; there is no eBPF execution claim.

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

## Root cause

Registration ownership and invocation ownership have different counts.
Undoing one registration does not drain its three running calls. Observing
the first completion does not establish that the other frames have released
the old entry and payload. A runtime must account for every such active
user before retirement. Waiting for them preserves this measured behavior
but retains the old state while they sleep; cancellation or restart requires
separate reasoning about Linux behavior.

## Options and trade-offs

Tracking only the registration is cheap but cannot characterize the observed three active users. Quiescence must cover all entered frames and their captured payloads; preserving them costs retained state and can wait through sleeps. Observing the first completion is insufficient, as the staged release demonstrates. Cancellation, restart or dispatch suppression might change future progress and requires separate source reasoning; no such compiled runtime was tested. The diagnostics' callback counts are observations, not a requirement for per-call product counters. [Design P4/P5](../../docs/design.md) keeps whole-call lifetime and faithful Linux effects, with stock admission and performance measured separately from these native tests.

## Decision and rule location

This extends the [one-shot callback lifetime lesson](timer-lifetime-and-deadlines.md#px1-posix-timer-running-callback)
with actual overlapping invocations, under the existing
[effect retirement obligation](effect-ledger-retirement.md).
[Design P4/P5 and Safety](../../docs/design.md) own the rule. No product retirement mechanism was established.

No invocation entered after stop return in this bounded run, including a
final 50 ms observation window. That is not a proof that no later dispatch
can occur: all case state stayed allocated until process exit and all code
stayed mapped. glibc helper threads were not counted as callbacks or claimed
retired. The experiment does not test rearming, BTF migration, kernel timer
callbacks, sleeping-call restart or actual reclamation.

## Notice it early

Confirm several distinct callback task IDs at their exact sleeping gates, then release them one at a time after stopping the producer. Account for every captured state user before ending its payload lifetime. Keep the chosen stopping count separate from timer-expiry count or a claim of no later dispatch; the cited control retains all state through process exit.

## Related lessons

[Entered one-shot callbacks](timer-lifetime-and-deadlines.md#px1-posix-timer-running-callback), [queued code/state holders](px1-queued-callback-state.md), [work generations](px1-work-flush-generations.md), [effect retirement](effect-ledger-retirement.md), [periodic expiry counts](px1-periodic-expiry-count.md).
