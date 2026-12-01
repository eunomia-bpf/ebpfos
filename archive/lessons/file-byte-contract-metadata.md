# File-byte continuity did not establish complete file semantics

Preserving append bytes and file identity does not preserve every Linux file effect. Timestamps, privilege stripping, mappings and other call paths need their own compiled behavior and observations.

## What happened

The 2026-08-15 [historical experiment-real-file-20260815T025641-0700/plan-review-round-2](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-2.md) identified timestamps and file_remove_privs as missing from the claimed scalar read/write semantics. [historical experiment-real-file-20260815T025641-0700/implementation-feasibility](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/implementation-feasibility.md) also records mmap attach races, alternate I/O callers and stale native page-cache state. Round 3 limited the contract to append bytes, offsets and named identity/authority observations. The no-concurrent-mmap premise was explicit; no complete VFS extinction was demonstrated.

## Root cause

The proposed claim exceeded the restricted provider’s implemented effects and mediated source paths.

## Options and trade-offs

A narrow declared contract enables useful diagnostics but cannot stand for unmodified Linux. Hooking only scalar syscall names misses direct iter callers; forbidding other paths restricts the workload. Compiling the complete Linux closure and metadata effects fits P1/P4 at greater effort and verification cost. Neither exact bytes nor stock admission establishes a performance or whole-VFS result.

## Decision and rule location

[Design P4/P5 and Measurement](../../docs/design.md) owns faithful Linux behavior and differential evidence; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids promoting bounded checks to proofs. The native/BPF file slice was retired; complete compiled switching remains open.

## Notice it early

Enumerate metadata effects, all direct method callers and concurrent mmap enrollment. Compare more than the byte buffer, and keep excluded behavior explicit.
