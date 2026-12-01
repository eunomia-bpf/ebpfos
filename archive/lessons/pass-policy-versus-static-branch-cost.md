# A PASS policy measured the complete hook path

A policy returning PASS still pays every operation required to reach and invoke it. Its overhead cannot be assigned to a static branch alone when context construction, lookup mode and dispatch also change.

## What happened

The [June 15 performance survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-namei-ext-performance-root-cause-survey.md) traced PASS through RCU-walk downgrade, context initialization, cgroup/effective-array lookup, run-context setup and BPF invocation; readdir repeated that work per entry. Raw `results/phase1/20260615T-kvm-bench-release-sample-pilot/bench.jsonl` showed aggregate access medians around 205 ns/op for baseline and 344 for PASS, with a separate small-batch PASS outlier at 1394.5 ns/op. The report withheld a static-branch-only attribution. Its [dispatch survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-namei-ext-dispatch-context-cost-survey.md) further distinguished global hook enablement from a current cgroup’s effective program list.

## Root cause

The control changed a whole invocation path while its interpretation named one instruction. The surveys establish the extra source operations; their individual cycle contributions were not independently measured.

## Options and trade-offs

Reporting full-path overhead is inexpensive and honest. Matched ablations and observation of actual context/dispatch work cost more experiments and can separate contributors, with retry and helper semantics preserved. Removing source work only because a test policy ignores it changes the interface. Stock admission does not validate a performance attribution; today’s compiler/runtime must preserve Linux effects while measuring their actual complete cost.

## Decision and rule location

The historical analysis treated PASS as a composite path and retained unsupported mechanism claims. [Design Performance/Measurement](../../docs/design.md) owns comparable source and honest costs; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns faithful architecture.

## Notice it early

Trace the full native and policy call paths before naming an overhead. List the work that differs and label unisolated cost assignments as hypotheses.
