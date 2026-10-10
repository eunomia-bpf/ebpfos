# mdtest could report a rate after failed stat operations

A benchmark that warns and continues after an operation failure can still include intended work in its throughput denominator. A positive rate and process success need not mean those operations succeeded.

## What happened

The [July 30 mdtest plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-plan-review.md) found a failed mdtest stat could warn while the planned item count contributed to the reported rate. The repaired protocol used official --warningAsErrors and rejected warning/error output before interpreting rates. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-implementation.md) passed host source feasibility; its first KVM attempts stopped before any mdtest phase. This is a source-backed oracle hazard, not an observed published failed-stat speedup.

## Root cause

The benchmark’s permissive warning contract differed from the experiment’s required successful-operation contract.

## Options and trade-offs

Use the benchmark’s actual hard-failure mode and confirm the namespace/counts, at small setup and validation effort. Retaining warnings is useful diagnostic evidence but cannot make intended counts completed operations. Patching reported rates or accepting only favorable rows loses the workload contract. Stock verifier acceptance cannot establish successful filesystem operations. Today’s same-source Linux performance comparison needs actual correct work; no speed result follows from this repair.

## Decision and rule location

The historical protocol rejected warned phases. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own correctness before timing interpretation.

## Notice it early

Force a known failed stat and inspect both the rate and exit status under the selected warning mode. Count actual successful work before reporting throughput.
