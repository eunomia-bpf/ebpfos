# Catch-up reported success without replaying work

A successful catch-up call can mean either completed work or an empty queue. Confusing those meanings prevents the caller from detecting a stalled migration.

## What happened

The 2026-08-15 [Step 0002 report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0002-20260815T132002-0700/step-report.md) preserves two failed streaming preflights: a zero-work ioctl returned success, contradicting the workload’s single-batch progress assertion. The repair returned EAGAIN for zero progress, retained partial multi-batch success and polled genuinely empty rings. The four-vCPU run `results/streaming-v3-kvm-20260815T205139Z/` then replayed 5,120 deltas. These were hand-written providers on the modified project kernel, not automatic Linux compilation or today’s completed runtime.

## Root cause

The return contract did not distinguish absence of work from completed replay; this is directly reported in the experiment.

## Options and trade-offs

Always returning success simplifies callers but can mask lack of progress. Reporting no-work separately allows retry without discarding partial completion, at modest protocol effort. Blocking until work arrives requires cancellation and ordering rules. These choices preserve real Linux work only when each delta is retained and replayed exactly once; stock memory-safety admission alone does not prove progress. No constant pause or throughput result followed.

## Decision and rule location

The historical ioctl was repaired and later retired. [Design Execution/P5](../../docs/design.md) owns faithful continuation and replacement; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded evidence. Compiled-runtime migration remains open.

## Notice it early

Test empty, partially consumed and nonempty queues. Require a monotone replay frontier or an explicit no-progress result, and preserve already completed work.
