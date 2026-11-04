# A repaired final counter did not restore earlier caller returns

An additive merge can recover a shared counter's final value after old and
replacement objects diverge while leaving already returned operation values
different from the required single-object history. Final-state equality alone
does not establish rollback equivalence.

## What happened

On 2026-10-10, [52a6782b](https://github.com/eunomia-bpf/ebpfos/commit/52a6782b9b314458834f2f8fd4e0fbb7d6052585)
published [96 native KVM cases](../../experiments/proto/archive/runtime/rollback-counter-copyback/analysis.md)
and a [98-record CSV](../../experiments/proto/archive/runtime/rollback-counter-copyback/measurements.csv)
under `results/px1-rollback-counter-copyback-20261010a/`. Atomic delta merging
matches the separately executed single-counter replay's final total in 24/24
cases, but the old caller's return matches in only eight. Across all policies,
24 cases have the correct final total and a different old return. Native
separate-object operations are valid; one shared replay is an extra contract.

## Root cause

In the sixteen atomic-merge cases where the old addition precedes reconciliation,
that operation has already returned a value excluding the replacement increment.
Later repair cannot change that earlier observation. The completion-gated
experiment establishes these specific orders, not all concurrent histories.

## Options and trade-offs

Accepting only final equality simplifies state checking but weakens the stated
abstract rollback contract. Preventing the candidate from escaping until commit
needs staging and may delay publication. Allowing exposed operations requires
a history/observation protocol in addition to a field merge, at greater design
and proof effort. Replaying an operation or forcing reload can change source
results and cannot be assumed faithful. No generic solution, BPF admission or
runtime cost is measured. [Design's abstract-state and rollback requirements](../../docs/design.md)
must state which observations are preserved.

## Decision and rule location

The successful atomic merge is limited to additive final state with a known
base. General migration, alias rebinding and history restoration remain open
under [design switching](../../docs/design.md); this lesson adds no new repository rule.

## Notice it early

Compare actual returned values and event order with a separately run native
reference history, as well as checking final storage. Retain cases where final
values agree but earlier returns differ; the linked module's pass includes them.

## Related lessons

[Copyback lost updates](px1-rollback-counter-copyback.md),
[escaped references](px1-rollback-published-reference.md),
[store events versus final values](store-event-versus-final-value.md).
