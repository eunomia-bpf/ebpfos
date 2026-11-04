# A Make recipe lost status in the next shell

Variables assigned in one Make recipe shell do not survive into a later recipe line’s shell. A runner can finish while its surrounding record loses the exit status or emits invalid JSON.

## What happened

The [June 15 run-order implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-run-order-system-metrics-implementation.md) records `results/phase1/20260615T-kvm-bench-order-metrics-pilot/` producing a bench-done JSON record with an empty status value, despite a runner summary indicating success. The status variable was set on one line and read by printf/test in new shells. The repair wrote bench-status.txt and read it for the record and final verdict. The v3 KVM pilot retained status 0, 35 benchmark rows and 70 latency rows; it remained a one-sample diagnostic.

The [July 26 FxMark implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-implementation.md) records the recurrence in full-v2: all 50 boots and 450 observations completed, but three recipe lines shared expected through separate shells, so the top-level count check compared against an empty value. Keeping those checks in one shell and running the repaired finalizer recovered the existing raw matrix without rerunning or modifying boots. `results/experiments/fxmark-rq2/20260726T-rq2-fxmark-full-v2/` remained running until that finalization passed; a later completed-root negative test left its saved outputs unchanged. Finalization repair supplies no independent new execution or improvement in measured throughput.

The July 29 [DMTCP attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-checkpoint-restore-kvm-preflight-attempt-3.md) failed even earlier: UID/GID assignments on a preceding recipe line vanished before setpriv, which rejected empty reuid. Recording 1000 in runtime-identity.json had not made those variables available. Inline stat lookups in the consuming shell repaired the command, but the three-attempt protocol closed without another guest run. Raw results/experiments/checkpoint-restore-preflight/20260729T001040Z/. No focused checkpoint condition executed.

## Root cause

The recipe assumed a shell-variable lifetime longer than Make’s invocation boundary. The report directly identifies separate shells as the cause.

## Options and trade-offs

Keeping dependent operations in one shell is concise but requires careful failure propagation. A per-run status file survives recipe boundaries and lets later diagnostics run, at modest I/O and orchestration cost; it must represent that invocation rather than stale content. Ignoring final status or repairing only JSON syntax would hide the actual runner result. This reporting repair changes no Linux semantics or stock admission, and creates no performance evidence beyond the executed diagnostic.

## Decision and rule location

The historical recipe persisted the runner status explicitly. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest raw outcomes; [design Measurement](../../docs/design.md) owns bounded execution claims.

## Notice it early

Follow shell-variable scope across actual recipe lines. Validate emitted records and compare the runner’s exit status with the wrapper’s final status on both successful and failed execution.
