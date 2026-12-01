# Readdir policy invocations exceeded the names returned

An invocation counter can exceed user-visible operations because Linux retries a candidate after an output buffer fills.

## What happened

On 2026-07-29 [3e4e35ba](https://github.com/eunomia-bpf/ebpfos/commit/3e4e35ba) records complete 8,194-name output but 8,204 readdir policy invocations in KVM. [The failed preflight](https://github.com/eunomia-bpf/ebpfos/blob/3e4e35ba/docs/tmp/2026-07-29-rq2-fxmark-readdir-kvm-preflight-attempt-1.md) retains `results/experiments/fxmark-readdir-preflight/20260729T075043Z-fxmark-readdir-preflight-v1/`.

## Root cause

The hook ran before filldir accepted the dirent. A full getdents64 buffer rejected the candidate, which tmpfs retried in the next syscall.

## Options and trade-offs

Equating names and invocations is cheap and wrong here. Counting fixed-4-KiB nonempty calls gave the exact scoped equation: retries = calls − enumerated directories; invocations = returned entries + retries. Complete unique-name validation remains necessary. This adds small measurement effort, preserves Linux and stock verification, and supports P4 without generalizing to arbitrary filesystem iterators or performance.

## Decision and rule location

The historical runner/analyzer use the scoped retry equation. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the bounds of execution evidence.

## Notice it early

Check where instrumentation runs relative to a callback’s accept/reject decision; force buffer-boundary retries.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [regular file create callback](regular-file-create-callback.md).
