# Tracer arrival order did not define syscall real-time order

The order in which a tracer receives stopped-process events is not necessarily the application’s invocation/response order across CPUs. An invented order can invalidate a linearizability oracle.

## What happened

The 2026-08-15 [historical experiment-real-file-20260815T025641-0700/plan-review-round-2](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-2.md) rejected waitpid arrival order as cross-process real time. [historical experiment-real-file-20260815T025641-0700/plan-review-round-3](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/experiment-real-file-20260815T025641-0700/plan-review-round-3.md) records a global order assigned immediately before resuming syscall-entry/exit stops. The experiment then checked read intervals in that declared order. This is an oracle design correction, not proof of every native scheduling history.

The earlier [July 31 target-lifetime review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) found a response timestamp captured before serialized raw-event emission; equal timestamps could then impose false precedence on a later invocation. The repair assigned a shared monotonic event sequence inside the JSONL serialization and retained timestamps only as observations. A subsequent review separated the immediate openat return boundary from later content/yield/fstat checks, which had widened the recorded selection interval. It also corrected misplaced result/device/inode emitter arguments and fork-shared operation IDs. These are reviewed oracle repairs: descriptor validation remains independent and does not redefine when the lookup completed. The July history order and August tracer resume order are different declared observers, each bounded by its actual instrumentation.

## Root cause

The proposed observer ordering described notification delivery rather than the point at which the stopped application could perform or complete its syscall.

## Options and trade-offs

Arrival order is easy to collect but can create false precedence. Resume-point intervals cost tracer bookkeeping and perturb scheduling, yet supply an explicit observable order. Kernel self-reported order is cheaper but is not an independent oracle. None of these choices changes stock verifier rules; tracing overhead must not be mistaken for product performance.

## Decision and rule location

[Design P4/P5 and Measurement](../../docs/design.md) owns faithful Linux behavior and differential evidence; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids promoting bounded checks to proofs. The native/BPF file slice was retired; complete compiled switching remains open.

## Notice it early

Write down when each timestamp/order is assigned relative to stopping and resuming the tracee. Test histories with overlapping calls on different CPUs.
