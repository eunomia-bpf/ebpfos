# One LLVM module did not contain every possible callback

Enumerating address-taken functions in one module is unsound when an external caller can pass another module's callback. A signature match describes possible types, not a closed target set.

## What happened

On 2026-09-19 [f9b89bfd](https://github.com/eunomia-bpf/ebpfos/commit/f9b89bfd) measured roughly 155 signature-compatible candidates per indirect site and tried field/store coordinates. [d26d9417](https://github.com/eunomia-bpf/ebpfos/commit/d26d9417) then replaced indirect calls with signature-wide dispatch; [c3ce2b90](https://github.com/eunomia-bpf/ebpfos/commit/c3ce2b90) reported 1,506 converted sites.

[c211e248](https://github.com/eunomia-bpf/ebpfos/commit/c211e248) withdrew that result with a linked two-module counterexample: a public `run` received an ops table from the second module, and the transformed result changed from 1005 to 132491360805928. Requiring internal/private storage that was immutable or unwritten and unescaped reduced sound coverage to two sites. [8e0e251d](https://github.com/eunomia-bpf/ebpfos/commit/8e0e251d) concentrated remaining indirect calls into typed portals, explicitly retaining their unverified `callx` and extra frame cost. These are host LLVM execution/codegen observations, not stock admission or a BusyBox run.

## Root cause

The analysis treated its link unit as the whole runtime world. Heap objects, escaped storage, registration and externally supplied parameters can carry functions absent from that unit.

## Options and trade-offs

Signature enumeration is cheap but either very large or incomplete. Sealed local storage gives a small sound scope at low coverage. Whole-program field/value flow plus registration effects costs more analysis and must retain every reachable target; it enables typed direct dispatch with potential call savings, but no performance result follows here. A portal containing `callx` preserves host behavior and localizes a diagnostic without making it acceptable to the stock verifier, and consumes a frame. Today's design requires closed targets before admission.

## Decision and rule location

[Design Calls through function pointers](../design.md) includes initializers, stores, registrations and value flow, and refuses an open target set. [Indirect callx](indirect-callx.md) records the separate opcode rejection.

## Notice it early

Link a caller that supplies a callback from another unit. Track escape and mutation, distinguish unresolved targets from a proved empty set, and inspect residual `callx` after optimization.

## Related lessons

[Indirect callx](indirect-callx.md), [static-call bindings](static-call-bindings.md), [callable-storage effects](callable-storage-derived-pointers.md).
