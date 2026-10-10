# LLVM callx was not stock-verifier input

LLVM can emit BPF indirect-call instructions for kernel function pointers, but the configured stock verifier rejects that opcode. Code generation success therefore does not establish admission.

## What happened

[9cb775e1](https://github.com/eunomia-bpf/ebpfos/commit/9cb775e1) records opcode `0x8d` (`callx`) and the stock unknown-opcode failure. [3ef891ec](https://github.com/eunomia-bpf/ebpfos/commit/3ef891ec) on 2026-10-07 specifies dispatch over traced field targets. The [function-pointer idiom](../idioms/function-pointer-calls.md) and [SC indirect archive](../history/2026-10-10-sc-static-calls-rounds.md) record stores, initializer and registration analysis, including unresolved flows.

## Root cause

The backend ISA output and verifier-supported instruction set differed. Inference: type compatibility alone was insufficient to establish a closed callable target set.

## Options and trade-offs

Keeping callx is low effort but cannot be admitted on this stock target. A blanket type-based dispatch preserves possible targets conservatively but increases code size and dependencies. Field/value-flow analysis plus direct-call dispatch costs analysis effort and fits P3/P5; one-member sets are cheap, larger sets need measured dispatch cost. Unknown flows remain unadmitted rather than acquiring trusted native targets.

## Decision and rule location

[Design Calls through function pointers](../design.md) requires closed sets and verified BTF-compatible targets; the stock verifier is unchanged.

## Notice it early

Disassemble emitted calls and check `0x8d` before loading. Trace all stores and registrations, not just initializer addresses.

## Related lessons

[callable storage derived pointers](callable-storage-derived-pointers.md), [static call bindings](static-call-bindings.md), [barrier dependency closure](barrier-dependency-closure.md), [native imports](native-imports.md).
