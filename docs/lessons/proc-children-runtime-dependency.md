# The service runner depended on a disabled proc interface

A workload runner can time out before its advertised readiness probe when an earlier process-observation step requires a kernel configuration option that the guest lacks.

## What happened

The July 28 [V2 attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-3.md) and [result review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-result-review.md) record another failed service-start wait after moving served files to guest-local storage. The source first read /proc/<master>/task/<master>/children; CONFIG_PROC_CHILDREN was disabled in the tested kernel. The short-circuit prevented the HTTP check after a failed worker read. Raw: results/experiments/service-config-rotation-preflight/20260728T-service-config-rotation-v2-preflight-v3/. The review identifies this as the strongest source-backed explanation, not a logged proc errno. Zero published successful poll attempts alone does not prove zero HTTP requests.

## Root cause

The runner had an undeclared dependency on an optional proc interface. Earlier permission explanations did not establish the root cause of this later timeout; the missing-interface attribution is an inference from configuration and control flow.

## Options and trade-offs

Enabling the actual proc feature preserves the intended worker-observation method with a kernel rebuild; it is a diagnostic configuration choice, not a new substrate operation. A different process-observation method avoids that dependency but must still identify real workers and reloads. Longer waits cannot create a disabled interface. Neither remedy proves stock admission, completed service rotation or a performance benefit; today’s compiled kernel must implement whichever Linux interface its workload actually uses.

## Decision and rule location

The V2 protocol closed without a successful formal result. The precise runtime error remained unlogged. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) require the actual workload boundary and honest failure scope.

## Notice it early

Probe each required proc file in the guest before launching the service, and preserve the first failing operation and errno rather than only the final readiness timeout.
