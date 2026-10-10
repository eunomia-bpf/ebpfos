# Recording teardown did not establish when it happened

An event count proves that an operation occurred, not that it occurred at the point required by a continuation experiment.

## What happened

On 2026-08-01 [021c016b](https://github.com/eunomia-bpf/ebpfos/commit/021c016b) records review finding that the S16 finalizer counted teardown without ordering it. The repair required raw positions `open-directory < teardown-policy-before-dirfd < openat-create`; it also aligned direct/selected detail strings so incidental report differences did not reject the same identity result. These are pre-KVM review findings, not a passed continuation run.

## Root cause

The finalizer checked event presence rather than the lifetime interval under test.

## Options and trade-offs

Checking observed positions adds small analysis effort and preserves the intended descriptor semantics. More samples with the same presence check would not test the missing ordering. The repair changes no Linux or stock verification. P4 requires the claimed interleaving; it supplies no component retirement proof under P5.

## Decision and rule location

The historical S16 finalizer uses explicit ordering. [AGENTS.md](../../AGENTS.md) owns the distinction between review, bounded tests and proof.

## Notice it early

Write the required happens-before sequence before running, then test a log containing all events in the wrong order.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [switching proof scope](switching-proof-scope.md), [namei ownership boundary](namei-ownership-boundary.md).
