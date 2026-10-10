# Old workload numbers named different current cases

Reusing a short workload ID for a different operating-system workflow makes plans and result interpretation ambiguous. A reader can attribute an old cache test to a new service-configuration case.

## What happened

The [July 26 infrastructure audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-unified-experiment-infrastructure-audit.md) found old W1 Redis, W2 nginx and W4 ccache paths beside a new W1–W7 portfolio where W4 meant service configuration. It also found the workload README pointing to removed `configs/eval-osdi/workload-sources.mk`. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-unified-experiment-infrastructure-implementation.md) moved old evidence into explicitly named legacy paths, separated formal case ownership and preserved existing public targets and raw outputs. The report records the scoped KVM regressions; this was a naming/organization repair, not a new source-system reproduction.

## Root cause

The same identifiers were retained across a taxonomy change without an explicit historical namespace; the audit directly reports the conflict.

## Options and trade-offs

Descriptive suite names cost longer paths but retain what actually ran. Renaming historical raw outputs breaks existing evidence; marking them legacy preserves links at modest documentation effort. Reusing numbers saves typing but loses subject identity. None changes Linux fidelity or stock verifier acceptance; comparing the wrong rows can corrupt a performance claim. Current implementation roles should identify actual compiler or OS work.

## Decision and rule location

[AGENTS.md Rule hygiene and Execution evidence](../../AGENTS.md) owns one rule location and actual execution claims; [design Measurement](../design.md) owns native comparison and compiled execution. The historical namei runners were retired, so these repairs do not complete the present compiler.

## Notice it early

Read a suite ID alongside its source system, operation and era. Check stale routing paths when changing the portfolio; keep old evidence clearly dated.
