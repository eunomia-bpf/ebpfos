# Aggregate operation latency included sample output

A timer around an instrumented loop includes formatting and writing observations. Dividing that duration by operation count can report logging cost as filesystem latency even when individual operation timers are correct.

## What happened

The July 14 [metric repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-14-agent-workspace-matrix-rq2-hard-gates.md) inspected `results/experiments/agent-workspace-matrix/20260714T224916Z-9b4f6dec/` and found JSONL sample emission inside the aggregate timer. Both namei_ext and FUSE stat/readdir runners changed to summing per-operation measured durations. The corrected modified-kernel KVM run `results/experiments/agent-workspace-matrix/20260714T225035Z-deaf17c0/` retained 300 samples and zero failed rows. The report still required source-workload and FUSE-fairness review; corrected timing was not final paper evidence.

## Root cause

The aggregate timer enclosed sample serialization instead of only the operations whose latency it named. This is explicitly diagnosed in the report.

## Options and trade-offs

Summing actual operation durations excludes observation output with small implementation effort but retains clock overhead. Timing a quiet batch amortizes clocks but yields a batch mean, not individual tails; see [batch quantiles](batch-quantiles-versus-call-latency.md). Matching instrumentation across arms reduces asymmetry without proving its overhead harmless. This repair changes no Linux semantics or stock verifier acceptance; it changes which performance quantity was measured.

## Decision and rule location

The aggregate timers were repaired in both historical runners. [design Measurement](../design.md) owns matched measurement and [AGENTS.md Execution evidence](../../AGENTS.md) owns raw sampling limits.

## Notice it early

Draw the timed interval around the actual code. Compare aggregate values with the raw sample sum and account separately for output, parsing and flush work.
