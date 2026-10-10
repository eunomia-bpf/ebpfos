# Success/error normalization erased syscall return values

Two successful system calls can return different byte counts or other meaningful numbers. Reducing all returns to success versus error can accept a semantic difference the differential oracle was meant to detect.

## What happened

The [August 1 semantic formal-V1 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-formal-v1-review.md) rejected the broad claim from three otherwise completed guest boots because the comparator discarded every successful numeric return. Protocol V2 normalized only descriptor numbers and compared ordinary returns and byte counts exactly. Raw V1: results/experiments/semantic-continuation/20260801T133000Z-semantic-formal-v1; [V2 result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-formal-v2-result.md) records the fresh repaired matrix. The defect was an observed comparator/claim gap, not a reported actual unequal byte count accepted in V1.

## Root cause

The comparator applied one coarse normalization rule to source APIs with different result meanings.

## Options and trade-offs

Normalize only values whose identity is legitimately process-local, such as successful descriptor numbers, and retain exact semantic values otherwise. This costs operation-aware oracle work. Exact equality of arbitrary descriptor integers would reject valid independent runs; success-only comparison loses short-I/O and other Linux results. Today’s compiled source must preserve those API conventions under stock admission. An oracle repair alone establishes no compiler speed or complete equivalence.

## Decision and rule location

The historical comparator became return-kind-aware and V1 stayed bounded. [Design P4 and Measurement](../design.md), [source error/result channel](source-error-result-channel.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own original results and honest differential claims.

## Notice it early

Use two positive but unequal read/write counts as a negative control, alongside different descriptor integers representing the same successful operation.
