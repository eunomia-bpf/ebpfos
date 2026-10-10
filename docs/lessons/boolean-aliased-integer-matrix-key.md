# A Boolean worker count aliased worker one in Python

Python Boolean values compare equal to integers zero and one. A matrix parser that accepts them as ordinary counts can match malformed JSON to a valid experiment key.

## What happened

The [July 28 readdir implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation-review.md) identified Boolean worker values aliasing worker one. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation.md) records strict JSON integer typing and analyzer rejection checks before KVM. The corrected frozen preflight passed in `results/experiments/fxmark-readdir-preflight/20260729T081348Z-fxmark-readdir-preflight-v3/`, as reviewed in [preflight review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-preflight-result-review.md). The source identifies a parser hazard and its tested rejection; it does not report a real KVM collector emitting Boolean worker values.

## Root cause

The analyzer used a language-level equality relation broader than the workload’s integer-count contract. This is the review’s finding.

## Options and trade-offs

Explicit type checks cost little and distinguish the actual input domain. Coercing every value is convenient but can silently change a run’s meaning. This is an orchestration parser check for an observed code defect, not a stock-verifier or component-signature gate. Product C++ code still needs its own actual source types; the repair supplies no runtime performance gain.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns actual failures and useful checks; [design Measurement](../design.md) owns honest workload and timing scope. These orchestration repairs change neither Linux semantics nor stock verifier acceptance and prove no present product speed.

## Notice it early

Include true, false, strings and fractional numbers when checking a numeric JSON field. Validate the type before using equality, set membership or a tuple key.
