# A recreated timer timeout did not retain its original expiry

A timer’s live state includes its outstanding deadline, not just callback type and original timeout duration. Recreating the duration from a new arm time changes the event’s expiry.

## What happened

On 2026-10-10 [a8b6af07](https://github.com/eunomia-bpf/ebpfos/commit/a8b6af07) ran a four-vCPU native KVM hrtimer control with a 200 ms monotonic one-shot. Canceling pending work, manually moving payload fields and restarting the full relative timeout shifted expiry 51.21–52.17 ms in eight cases. Saving/rearming the absolute future expiry preserved it in eight cases. The forty-case report includes separate overdue/skip controls; all eventual callbacks and payload/default checks passed. Evidence: [the report](../../experiments/proto/archive/runtime/timer-deadline-migration/README.md), `results/px1-timer-deadline-20261010a/console.log.gz`. Both native bodies stayed mapped; no concurrent producer or active old callback existed.

## Root cause

A relative timeout measures from the new arm time. The saved absolute expiry describes the already outstanding event, so duration alone is insufficient registration state.

## Options and trade-offs

Retaining absolute expiry preserves the future phase with small state-transfer effort. Restarting duration is simple but changes the tested Linux timing behavior. Keeping a registration live while changing its callback might avoid cancellation delay but needs additional ownership/concurrency proof and was untested. P4/P5 require faithful state/effects and compiled stock-admitted switching. Forced migration pauses dominate timings; they establish no latency bound or ordinary-call price.

## Decision and rule location

[Design Safety](../design.md) owns abstract-state preservation and effect rebinding. The diagnostic uses manual migration and adds no product runtime or admission rule.

## Notice it early

Compare the actual arm expiry before/after replacement, not just the configured timeout. Test future and already-passed deadlines separately.

## Related lessons

[px1 overdue timer notification](px1-overdue-timer-notification.md), [px1 callback entry snapshot](px1-callback-entry-snapshot.md), [px1 periodic expiry count](px1-periodic-expiry-count.md).
