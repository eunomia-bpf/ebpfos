# A quantile of batch averages was called syscall tail latency

Timing a batch and dividing by its operation count produces an average for that batch. A percentile over those averages is a different quantity from the percentile of individual syscall latencies.

## What happened

The 2026-06-15 [performance root-cause survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-namei-ext-performance-root-cause-survey.md) found 20 four-operation samples with outliers driving the reported p99: access policy reached 2,539.5 ns/op. Rows actually contained 4, 20 or 256 operations. It retained the raw values and moved to 64-operation batch controls, without establishing a per-syscall p99. Raw `results/phase1/20260615T-kvm-bench-release-sample-pilot/bench.jsonl`.

## Root cause

The benchmark aggregated elapsed time before computing a quantile, and the interpretation omitted that sampling unit.

## Options and trade-offs

Larger batches amortize clock overhead and reduce scheduler noise but still measure batch averages. Per-call samples describe syscall tails while adding timing/instrumentation cost. Dropping outliers or raising thresholds hides observations. Matched sampling supports useful performance comparison; neither sampling method changes Linux semantics or proves stock admission.

## Decision and rule location

The namei_ext route was retired. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require evidence for the operation actually measured; these historical numbers do not establish present compiler performance.

## Notice it early

Record the timing unit, operations per row and sample count beside each quantile. Use latency units that match the raw observations.
