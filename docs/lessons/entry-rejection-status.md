# A rejected entry returned zero without recording its fault

An entry that refuses execution must not expose its unwind placeholder as a successful source result. Result values and failure status need separate handling, especially for nested calls and valid zero or void results.

## What happened

On 2026-10-05 [f57de733](https://github.com/eunomia-bpf/ebpfos/commit/f57de733) reproduced a zero-result/zero-fault bug. The [native runtime record](../history/runtime-before-end-state/README.md) describes mismatched context stubs: a stub from another program, or one called under the wrong export lease, returned an unwind placeholder without faulting the matching invocation. Kernel `5ed9fab6c` made typed exit report `-EPROTOTYPE`, preserved any earlier fault, and restored parent usability after child exit. An unrelated interrupted BPF run could not fault the interrupted lease. Four-vCPU KVM covered 300 rejection checks, 200 parent calls and 300 fresh calls. Raw: `results/s-entry-fault-propagation-20261005/fault-only/`. No composed BusyBox gain was claimed.

## Root cause

Inference: early entry rejection bypassed the normal error-recording path, while the placeholder zero overlapped a legitimate source return. Nested scope identity determined which invocation owned the error.

## Options and trade-offs

Returning a sentinel alone is low effort and fails for valid zero/void or full-width results. Separate failure state preserves result semantics but requires precise nesting, first-fault preservation and cleanup. Replaying the native function after a partial effect risks duplicate work; a correct status channel does not prove rollback. A compiled runtime must solve the same generic error and rollback obligations under [Design Safety/P4](../design.md), without reviving the native lease API. No performance improvement follows merely from fixing status propagation.

## Decision and rule location

The observed status bug was fixed in the transitional runtime, later retired under [Design Not part of the design](../design.md). Design Safety owns failure-before-commit rollback. General effectful-call recovery remains open.

## Notice it early

Test invalid entries whose valid source result can be zero or void. Observe result, first fault, active scopes and a fresh call after nested rejection; never infer successful execution from the placeholder alone.

## Related lessons

[Fault semantics](fault-semantics.md), [safe MSR fault status](msr-safe-fault-status.md), [execution context](execution-context.md).
