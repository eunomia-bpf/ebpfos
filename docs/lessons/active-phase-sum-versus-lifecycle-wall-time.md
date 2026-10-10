# The phase sum was reported as complete lifecycle time

The sum of timed active phases does not necessarily equal elapsed time from lifecycle start to completion. Reporting it as the primary wall interval can omit gaps, coordination and work between the measured phases.

## What happened

The August 7 [ConfigMap quantitative review](https://github.com/eunomia-bpf/ebpfos/blob/5657e577/docs/tmp/2026-08-07-kubernetes-configmap-quantitative-plan-review.md) found an inconsistent initial root state and an analyzer using the active-phase sum where the frozen metric required a begin-to-end wall span. The repaired interval began with a fresh sample parent and no condition-specific roots/cgroup, before mutations, and ended after rollback consumer acknowledgement. The analyzer selected wall_span_ns and checked phase sums separately. The final reread admitted one later KVM preflight; this record is review/host evidence, not a timing result.

The August 8 [formal review](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) then independently reproduced the primary wall-span results and checked setup additivity across 800 lifecycle rows. Its 256-path ratio 0.720 [0.680, 0.731] is a preloaded per-volume result; separately charging admission per volume changes the comparison. Raw: results/experiments/kubernetes-configmap-quantitative/20260808T142207Z-w4-quantitative-formal01/. Correct phase sums explain the primary interval rather than replacing it.

## Root cause

The specification and analyzer represented different time quantities; some setup was both assumed complete and described as timed. The reviews explicitly identify the contradictions.

## Options and trade-offs

A begin/end wall interval includes all work and waits within the stated lifecycle, at two timestamp observations. Separate phase sums explain attribution but omit intervening intervals unless independently reconciled. Starting after setup answers a narrower steady-state question and must include preparation costs elsewhere. These choices preserve Linux behavior and change no verifier semantics; actual admission and performance remain independent.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own matched measured work. The historical analyzer used the declared wall span. Current component costs must likewise state whether loading, migration and coordination are included.

## Notice it early

Specify the concrete start/end OS state and compare wall duration with phase totals. Investigate gaps without silently substituting the smaller sum.
