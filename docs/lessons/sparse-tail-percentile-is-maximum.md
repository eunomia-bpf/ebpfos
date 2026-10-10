# Twenty samples made nearest-rank p99 the maximum

A high percentile from a small sample can simply select the largest observation. Increasing operations per timed batch does not increase the number of distribution observations or resolve this sparse-tail interpretation.

## What happened

The [June 15 tail-density diagnostic](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-tail-sample-density-diagnostic.md) found nearest-rank p99 over 20 batch observations selecting the maximum: one lookup policy observation was 756 ns/op while the other 19 were about 395–408. With ten latency observations per sample, the new 200-row group had p99 452 and maximum 566. Raw: `results/phase1/20260615T-kvm-bench-ctx-init-split-batch64-v1/` and `results/phase1/20260615T-kvm-bench-ctx-init-split-tail10-v1/`. Denser sampling still failed native/PASS thresholds; it did not rescue the overall performance claim. See [batch averages](batch-quantiles-versus-call-latency.md) for the separate sampling-unit error.

## Root cause

The percentile algorithm and only 20 distribution rows left no observations above the selected p99. The report directly identifies the selection; the individual outlier’s cause remained unresolved.

## Options and trade-offs

Reporting the rank, sample count and maximum costs little and preserves the negative result. More genuine observations cost execution and can describe the measured batch distribution better, but shared preparations still limit independence. Per-operation timings address a different estimand at added clock/instrumentation cost. Deleting the maximum or changing thresholds conceals the observed tail. Linux fidelity and stock admission are separate prerequisites; today’s performance claims need the actual measured unit and uncertainty.

## Decision and rule location

Historical analysis retained the outlier, increased real observations and kept failed claims unsupported. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own bounded honest evidence.

## Notice it early

Calculate the percentile’s selected order statistic before interpreting it. State rows per group, batch operations and shared preparations; distinguish the maximum from a well-characterized tail.
