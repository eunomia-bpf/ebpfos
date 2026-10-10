# An untimed correctness audit perturbed later timed samples

Moving an exhaustive audit outside one sample timer is insufficient when that audit runs before later samples. It can warm caches or change filesystem state and thereby alter the comparison.

## What happened

The August 7 [ConfigMap review](https://github.com/eunomia-bpf/ebpfos/blob/5657e577/docs/tmp/2026-08-07-kubernetes-configmap-quantitative-plan-review.md) initially found full consumer serialization in the timer and source materialization audits before later timed conditions. After the first repair, a second review still found audits preceding subsequent samples. The final implementation used bounded timed acknowledgements, exported full consumer evidence after rollback, and completed the entire AB/BA timing matrix before separate source audits. These are pre-KVM review repairs; the record claims no observed audit-induced speedup.

## Root cause

The observer was scheduled between measured conditions rather than after all measurement, and exhaustive serialization differed from the desired application work. Cache/state perturbation is a plausible causal mechanism, not a quantified effect in this record.

## Options and trade-offs

Defer exhaustive audits until the matrix finishes, retaining the audit evidence with scheduling effort. Separate fresh audit roots preserve source observations without changing the timed roots. Auditing every measured transition improves immediate evidence but changes the workload and needs matched overhead treatment. The bounded consumer sequence must still observe the actual intended behavior. This changes measurement fidelity, not stock acceptance or source semantics; no numerical performance benefit is established by moving the audit.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own matched measured work. The historical matrix separated timed application observations from exhaustive later audits; [sample output in timers](sample-output-inside-operation-timer.md) records the related earlier timer contamination.

## Notice it early

Draw the complete boot sequence, including work between timers. Identify every cache-warming read, output serialization and filesystem walk before interpreting order-balanced samples.
