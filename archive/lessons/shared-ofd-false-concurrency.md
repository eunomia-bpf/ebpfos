# Several writers shared one serialized open file description

Multiple processes or vCPUs do not establish concurrent provider execution when all writers share an open file description whose position lock serializes the path.

## What happened

The 2026-08-15 [historical experiment-real-file-20260815T025641-0700/plan-review-round-1](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-1.md) rejected four writers inheriting one OFD because fdget_pos/f_pos_lock could serialize the full invocation. [historical experiment-real-file-20260815T025641-0700/plan-review-round-3](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-3.md) records four independent OFDs opened before enrollment, while retaining the parent’s FD. This was a repaired design confound, not a measured speedup or an observed data race.

## Root cause

The experiment confused independent processes with independent source resource instances. Linux’s shared-description lock could suppress the interleaving being tested.

## Options and trade-offs

Shared FDs accurately test one workload but cannot establish the intended provider concurrency. Independent descriptions expose that concurrency at modest workload effort while preserving the same inode and rights; they test a different declared sharing pattern and must be reported. Stock admission is unchanged. No throughput claim follows from removing the confound alone.

## Decision and rule location

[Design P4/P5 and Measurement](../../docs/design.md) owns faithful Linux behavior and differential evidence; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids promoting bounded checks to proofs. The native/BPF file slice was retired; complete compiled switching remains open.

## Notice it early

Trace the real lock and OFD identities before crediting overlap. Retain sharing semantics in the workload declaration and observe in-flight calls during migration.
