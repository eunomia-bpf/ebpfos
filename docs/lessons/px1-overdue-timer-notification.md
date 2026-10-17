# A passed deadline was still an outstanding notification

An expiry that passed during replacement does not imply its pending notification can be discarded. Preserved fields and an inactive replacement can still leave work permanently undelivered.

## What happened

On 2026-10-10 [a8b6af07](https://github.com/eunomia-bpf/ebpfos/commit/a8b6af07) forced a one-shot timer migration across its saved expiry. Rearming that past absolute deadline delivered one new callback 24.75–48.68 μs later in eight native KVM cases. Eight deliberate skip controls left no active timer and no callback through 20.85–21.02 ms observation; explicit repair arms delivered each event once. Evidence: [the report](../../experiments/proto/archive/runtime/timer-deadline-migration/README.md), `results/px1-timer-deadline-20261010a/console.log.gz`. Manual payload/default transfer passed; old code stayed mapped, old callbacks were inactive and writes were not an eBPF migration test.

## Root cause

Canceling removed the original delivery mechanism. A saved deadline is state, not a scheduler; skipping rearm because no duration remained failed to restore the outstanding event.

## Options and trade-offs

Rearming the saved past expiry recovered this one-shot notification at scheduling cost, necessarily late after the forced pause. Discarding it would be valid only for source behavior that actually discards overdue work. Avoiding the delivery gap requires a different tested protocol; no long pause can deliver on time while its sole timer is absent. P4/P5 require source-specific delivery state, not universal replay. Stock verification is unchanged; observed recovery is not a general liveness/latency proof.

## Decision and rule location

[Design Safety](../design.md) owns effect rebinding and preserved abstract state. The native control supplies a negative example, not a product timeout policy.

## Notice it early

After migration, inspect active registration and callback count together with saved expiry. Include a no-rearm control and verify repair delivery without claiming timely delivery.

## Related lessons

[px1 timer deadline state](px1-timer-deadline-state.md), [px1 work reopen empty check](px1-work-reopen-empty-check.md), [px1 periodic expiry count](px1-periodic-expiry-count.md).
