# Instruction values alone did not preserve machine effects

An instruction can return the expected integer while changing carry, overflow, direction flag or atomicity incorrectly. These effects drive later Linux control flow and memory access.

## What happened

The [P planner archive](../history/2026-10-10-p-planner-rounds.md) records defined bit scans, CMPXCHG, XADD old-value outputs and bit-string addressing in 2026-10-03–06. The [inline-assembly archive](../history/2026-10-10-p-inline-asm-rounds.md) records later signed SUB/CMP predicates, caller DF preservation across C memory intrinsics, and unlocked XADD/CMPXCHG at their actual addresses. It distinguishes 1,024-case KVM family differentials from unchanged or pending full-image gains.

## Root cause

Inference: modeling only the destination register missed architectural state that subsequent source instructions observe. LOCK and unlocked forms also have different concurrency guarantees.

## Options and trade-offs

Value-only rules are cheap but not Linux-equivalent. Over-strengthening every memory RMW to an atomic can add cost and obscure context guarantees. Complete register/flags/address semantics plus exact supported KOperations takes more effort and fits P1/P4. Stock acceptance is necessary but does not prove SMP ordering; family differentials need flags and neighboring bytes, with separate concurrency controls.

## Decision and rule location

[Design P1/P4](../design.md) requires per-instruction semantics and original ordering. [Per-CPU idiom](../idioms/per-cpu-pointers.md) preserves width, volatility and atomicity.

## Notice it early

List all read/written registers, flags and bytes, plus atomic/context requirements. Test failure paths, overflow and packed or unaligned operands.

## Related lessons

[llvm fence](llvm-fence.md), [execution context](execution-context.md), [assembly stack and vectors](assembly-stack-and-vectors.md).
