# A preloaded-policy lifecycle was not a cold-start result

A lifecycle measurement that excludes one-time policy load and attach can be valid for many volumes sharing an existing policy. It cannot support an unqualified cold-start advantage when that omitted cost changes the comparison.

## What happened

The August 8 [ConfigMap formal review](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) records 20 modified-kernel KVM boots and 800 passing lifecycle rows. At 256 paths the paired namei_ext/AtomicWriter ratio was 0.720 [0.680, 0.731] with a preloaded root-cgroup policy. Median load/attach was separately 12.937 ms; charging it per volume yielded a diagnostic ratio 1.099 [1.039, 1.136]. Smaller widths 4, 16 and 64 also lost. Raw: results/experiments/kubernetes-configmap-quantitative/20260808T142207Z-w4-quantitative-formal01/. The review explicitly withheld cold-start, universal and full-service claims.

## Root cause

The primary boundary intentionally reused one admitted policy across per-volume cgroup/map state. Applying the resulting number to a fresh policy deployment would omit actual work; the diagnostic calculation demonstrates that scope matters.

## Options and trade-offs

Reuse a loaded policy when the real architecture shares it, and report load/attach separately, at lower repeated setup cost but shared lifetime/ownership effort. Measure full cold startup when each instance loads independently. Amortizing over an assumed volume count needs a real deployment workload; omitting costs without scope is misleading. Today the stock loader and compiled runtime costs still belong to the stated component lifecycle, and this retired hook result supplies no stock whole-kernel speed evidence.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual matched scope. The historical result was restricted to the preloaded per-volume slice. Current [design Loading and switching](../design.md) distinguishes admission, publication and execution costs.

## Notice it early

List every operation before the primary timer and ask whether a fresh deployment repeats it. Report crossovers and losing sizes beside the favorable endpoint.
