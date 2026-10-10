# Two manifest entries tried to mount the same visible path

A trace can contain multiple logical records for one namespace destination. Materializing each record independently can duplicate an operation whose kernel API expects one mounted destination.

## What happened

The 2026-06-16 [W1 baseline implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w1-build-feature-baseline-implementation.md) retains errno 16/EBUSY in `results/phase1/20260616T-w1-build-baseline-smoke-v1/`. Redis and nginx external-dependency entries both named stdio.h in the same replay include directory. The runner attempted the bind twice. Deduplicating directory plus visible name repaired smoke v2; the [twenty-sample report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w1-build-baseline-release-run.md) passed all three baseline families. This was a harness error, not missing guest mount capability or a policy/verifier failure.

## Root cause

The manifest represented workload records, while the materializer needed unique namespace operations. The implementation explicitly reports this mismatch.

## Options and trade-offs

Deduplicating by full destination is small orchestration work and preserves the intended namespace. Deduplicating only by basename merges distinct directories; discarding duplicate trace events also corrupts operation-frequency accounting. Keeping every destination operation repeats mounts and increases setup cost or fails. Conflicting source mappings need an explicit semantic choice rather than silent deduplication. These are userspace oracle obligations, separate from stock admission; preserving the actual Linux namespace fits the current differential design.

## Decision and rule location

The historical runner materialized each directory/name once. [Design P4 and Measurement](../design.md) and [AGENTS.md honest failures](../../AGENTS.md) own faithful inputs and attribution. No new product admission check is proposed.

## Notice it early

Compare unique destination paths with manifest row counts before setup. Include shared includes across applications, same names in different parents and conflicting mappings in the review.
