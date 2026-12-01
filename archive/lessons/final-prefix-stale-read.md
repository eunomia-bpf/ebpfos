# A prefix of the final file could still be a stale read

A read can return an old but otherwise valid prefix of the eventual file. Final-state equality alone does not establish that the read was legal during its own invocation interval.

## What happened

The 2026-08-15 [historical experiment-real-file-20260815T025641-0700/plan-review-round-2](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-2.md) identified this false positive. [historical experiment-real-file-20260815T025641-0700/plan-review-round-3](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-3.md) requires each read’s bytes, EOF and offset to match a legal abstract write frontier inside its invocation/response interval, along with final equality. This was a rejected oracle design, not a claimed observed corrupted read.

## Root cause

The original checker discarded temporal state and validated only the final append-only byte string.

## Options and trade-offs

A final-prefix checker is cheap but admits stale results. Interval/frontier checking costs history capture and checker effort while preserving Linux’s declared read semantics. Synchronizing the workload until reads are trivially current avoids the hard concurrency question. Stock safety checks remain separate; no performance benefit was established.

## Decision and rule location

[Design P4/P5 and Measurement](../../docs/design.md) owns faithful Linux behavior and differential evidence; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids promoting bounded checks to proofs. The native/BPF file slice was retired; complete compiled switching remains open.

## Notice it early

Construct a history where a completed append precedes a read returning the old prefix. The oracle must reject it even when final bytes are correct.
