# Closed time arithmetic — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The transitional removal remains delivered (`a2df0567`, clean kernel
`e5604910b`). This step proves the
[field-write/aggregate design](../../docs/idioms/kernel-writes.md) on
`timespec64_add_safe`, `ns_to_timespec64` and the complete original
`set_normalized_timespec64` callee. No native binding, entry helper, kernel
change or rollout is introduced.

Source x86 LLVM returns small records in registers and flattens their by-value
arguments. The BPF frontend chooses a different aggregate ABI. Preserve the
source LLVM call types inside the component; ordinary `InlineFunction` removes
local aggregate-return interfaces while retaining every source body operation.
The C++ [subprogram pass](../../../tools/componentizer/component_link/register_results.h)
selects exact direct calls only, with local/non-variadic/non-noinline definitions
and an acyclic defined direct LLVM callee graph. Escaping/public interfaces,
indirect/missing callees, recursion, incompatible call types and musttail calls
remain unsupported. Inline assembly stays and still requires instruction
lifting and dependency resolution. This is not a general cross-component
by-value ABI converter.

Source debug scopes survive, and original field/range/global write declarations
stay on cloned writes with their function identity. Existing nested declarations
are preserved. No result buffer, extra object, inferred bounds/ownership,
source guard or alternative implementation is created. Standard LLVM inlining
preserves instruction effects and ordering; it neither edits BPF bytecode nor
changes verifier rules. The source-ABI test driver is also compiled LLVM code;
it supplies no entry or adapter for native Linux callers. The separate native
oracle retains original aggregate calls and original assembly.

| Object / caller context | BPF compilation | Admitted source bodies | Running source bodies | Differential evidence |
| --- | --- | ---: | ---: | --- |
| Same stack caller, register-call placement disabled | Fails: aggregate returns unsupported | Not attempted | 0 | No BPF execution |
| Register calls inlined, earlier map-backed operands | 3 bodies compiled | 0 | 0 | 1,024 native cases; no BPF cases |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-timespec-arithmetic-closures-20261007.tar.gz](../../results/u-timespec-arithmetic-closures-20261007.tar.gz), `results/u-timespec-arithmetic-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#timespec-arithmetic-closures).
