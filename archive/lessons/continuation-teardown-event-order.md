# Recording teardown did not establish when it happened

An event count proves that an operation occurred, not that it occurred at the point required by a continuation experiment.

## What happened

On 2026-08-01 [021c016b](https://github.com/eunomia-bpf/ebpfos/commit/021c016b) records review finding that the S16 finalizer counted teardown without ordering it. The repair required raw positions `open-directory < teardown-policy-before-dirfd < openat-create`; it also aligned direct/selected detail strings so incidental report differences did not reject the same identity result. These are pre-KVM review findings, not a passed continuation run.

The [formal-v1 review](https://github.com/eunomia-bpf/ebpfos/blob/f9aa34b4/docs/tmp/2026-08-01-semantic-continuation-formal-v1-review.md) subsequently observed that sequence in three modified-kernel KVM boots at `results/experiments/semantic-continuation/20260801T133000Z-semantic-formal-v1`, but rejected the broad claim: the controller checked identity without retaining its actual/expected device and inode, engagement covered whole cases, and success/error normalization lost exact returns. The [forward C/finalizer repair](https://github.com/eunomia-bpf/ebpfos/commit/f9aa34b4) retains identity fields and per-operation deltas, normalizing only successful descriptor numbers. These separate repairs matter because ordered events alone do not prove that the retained descriptor names the intended object or that later operations avoided policy.

The [formal-v2 result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-formal-v2-result.md) reports three fresh modified-kernel guests at `results/experiments/semantic-continuation/20260801T190000Z-semantic-formal-v2`, on kernel `b07117a3cb41826a34af5ca61e3e2c81dade793f`. Each selected S16 opened the directory, completed policy/target/cgroup teardown, then created, wrote, read, renamed and unlinked through that descriptor. Raw actual/expected identities agreed, and every post-teardown operation had zero target/PASS counter deltas. This is a bounded observed continuation result. It establishes neither revocation of already-open descriptors nor concurrent old-borrow retirement; the separate [RCU lifetime lesson](borrowed-target-overlap-oracle.md) retains that distinction and its negative full-sanitizer result.

## Root cause

The finalizer checked event presence rather than the lifetime interval under test.

## Options and trade-offs

Checking observed positions adds small analysis effort and preserves the intended descriptor semantics. More samples with the same presence check would not test the missing ordering. The repair changes no Linux or stock verification. Retaining actual/expected identities and deltas costs capture/analysis work but makes the claimed object and no-policy continuation independently inspectable, as the cited v1/v2 reports demonstrate. Closing or invalidating an already-open directory to force absence would change the Linux descriptor contract instead of testing it. Instrumented operation counters provide no performance estimate. P4 requires the claimed interleaving; the observed Linux descriptor continuation supplies no compiled component-retirement proof under P5.

## Decision and rule location

The historical S16 finalizer uses explicit ordering, and v2 separately retains object identity and no-policy deltas. Current [design P4/P5](../../docs/design.md) requires faithful source references and compiled switching; the old native VFS hook remains retired. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the distinction between review, bounded tests and proof.

## Notice it early

Write the required happens-before sequence before running, then test a log containing all events in the wrong order.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [switching proof scope](switching-proof-scope.md), [namei ownership boundary](namei-ownership-boundary.md).
