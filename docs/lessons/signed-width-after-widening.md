# Widening an unsigned value lost the intended 32-bit sign

Converting a 32-bit value to an unsigned representation before widening to a signed 64-bit type does not preserve the original 32-bit sign. Arithmetic shifts and signed comparisons can therefore change even while all bits survive the conversion.

## What happened

On 2026-09-23 [24ebda2c](https://github.com/eunomia-bpf/ebpfos/commit/24ebda2c) corrected the retired successor executor’s signed 32-bit operations. Arithmetic shift changed from `(s64)(u32)value` to `(s64)(s32)(u32)value`; signed comparisons changed from positive widened values to actual `s32` operands. The same commit changes [its historical tests](https://github.com/eunomia-bpf/ebpfos/blob/24ebda2c/tests/target-source-closure/test_target_successor_executor.py).

This is an inspected source/test correction, not an execution or admission claim. The [successor retrospective](../history/successor-retrospective.md) records the route’s abandonment; this lane did not run the deleted executor.

## Root cause

The intermediate unsigned cast discarded the intended signed interpretation before widening. High-bit-set 32-bit values became positive 64-bit values.

## Options and trade-offs

Unsigned widening is convenient but changes signed behavior. Representing source width/sign explicitly in LLVM IR costs compiler care and permits ordinary optimization without changing semantics. Hand-written opcode interpretation adds a second semantics implementation and is forbidden in the product; the old fix is evidence of that duplication risk. P2/P4 require C++ LLVM lowering and the stock JIT, with sign-boundary differentials. No performance or stock acceptance was demonstrated by this diff.

## Decision and rule location

[Design P2/P4](../design.md) owns width/sign fidelity; [AGENTS.md](../../AGENTS.md) prohibits a project-specific interpreter/JIT. The deleted executor remains historical evidence only.

## Notice it early

Test zero, the sign bit, all-ones and mixed upper/lower bits for every signed comparison and arithmetic shift after widening.

## Related lessons

[machine flags and atomicity](machine-flags-and-atomicity.md), [bpf call abi](bpf-call-abi.md), [product generators](product-generators.md).
