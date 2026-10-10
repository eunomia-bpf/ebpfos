# Static-call trampolines are mutable bindings

Linux static-call trampolines are small assembly stubs whose targets change at runtime. Treating their initial bytes as ordinary immutable functions loses updates and dependency edges.

## What happened

The [SC archive](../history/2026-10-10-sc-static-calls-rounds.md) records 374 static-call entries among unavailable bodies and initializers, update sites and tracepoint registrations. [3ccb12e3](https://github.com/eunomia-bpf/ebpfos/commit/3ccb12e3), 2026-10-07, made static calls runtime bindings. [e9099476](https://github.com/eunomia-bpf/ebpfos/commit/e9099476) corrected dependency claims after typed field targets were traced; [M2 closure history](../history/m2-closure-measurement-rounds.md) retains that correction.

## Root cause

Inference: source-byte availability was conflated with target-set closure. A trampoline’s initial jump cannot encode future registered callbacks.

## Options and trade-offs

Compiling eight-byte stubs is cheap but preserves only the current target and obscures type/update semantics. Treating every prototype-compatible function as a target is conservative but can explode closure size and include impossible edges. Binding analysis over definitions, updates and registrations takes effort, preserves Linux’s mutable-call behavior, and allows direct calls for single targets. It fits P5/P6 and still requires every actual target to be stock-verified.

## Decision and rule location

[Design Linux’s own mutable call bindings](../design.md) binds verified BTF-compatible targets and publishes updates through the switching protocol.

## Notice it early

Follow keys, update sites and registration flows before marking a trampoline resolved; preserve NULL and ABI-mismatched targets as explicit obligations.

## Related lessons

[barrier dependency closure](barrier-dependency-closure.md), [indirect callx](indirect-callx.md), [effect ledger retirement](effect-ledger-retirement.md).
