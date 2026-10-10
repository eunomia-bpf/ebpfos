# Instruction values alone did not preserve machine effects

An instruction can return the expected integer while changing carry, overflow, direction flag or atomicity incorrectly. These effects drive later Linux control flow and memory access.

## What happened

The [P planner archive](../history/2026-10-10-p-planner-rounds.md) records defined bit scans, CMPXCHG, XADD old-value outputs and bit-string addressing in 2026-10-03–06. The [inline-assembly archive](../history/2026-10-10-p-inline-asm-rounds.md) records later signed SUB/CMP predicates, caller DF preservation across C memory intrinsics, and unlocked XADD/CMPXCHG at their actual addresses. It distinguishes 1,024-case KVM family differentials from unchanged or pending full-image gains.

On 2026-10-10 the capability union in `boot_cpu_data` appeared in LLVM as
`{ i64, [88 x i8] }`. Requiring an `i32`/`i64` cell missed its initialized
scalar array. The MC byte-atomic rule now uses the actual initialized,
padding-free array span and word alignment, retaining neighboring bits and
byte SF/ZF. Evidence: `results/p-bitword-20261010.tar.gz`: 21/23 scoped compile
gains, three independently admitted original bodies, and 1,024 native/eBPF
KVM pairs with zero differences. Whole-image attribution remains WK's.
An attempted custom `i16` padding control was invalid for this pass:
`p-x86-lower` changes the module to the BPF DataLayout before lifting. Its
failed host output is retained; it establishes no source-layout preservation.

On 2026-10-03, [c8bd1c71](https://github.com/eunomia-bpf/ebpfos/commit/c8bd1c71) records a 64-bit `*ri8` lifting bug surviving a differential corpus restricted to 32-bit registers and immediates. Extending the host corpus to all 39 claimed forms covered 64-bit SUB/OR/XOR, negative immediates and `bsfq`; 100,000 inputs per form then matched the native oracle. This is a repaired instruction-width defect and a coverage lesson, not 39 stock admissions or a KVM execution claim. Test accepted operand forms and immediate sign extension, rather than one representative mnemonic alone.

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
