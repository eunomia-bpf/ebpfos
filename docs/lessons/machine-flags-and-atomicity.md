# Instruction values alone did not preserve machine effects

An instruction can return the expected integer while changing carry, overflow, direction flag or atomicity incorrectly. These effects drive later Linux control flow and memory access.

## What happened

On 2026-10-10 the XArray mark helpers returned CF from unlocked BTS/BTR64;
`xas_set_mark` used a nonvolatile LLVM assembly call with a memory clobber.
The existing unlocked descriptors returned zero, and the locked descriptors
had a stronger memory effect. Neither supplied the source contract. A separate
`local_bit64_carry` descriptor now retains one unlocked instruction and its old
bit; old images cannot bind it through the existing `bit64` ABI. Evidence:
`results/p-local-carry-20261010.tar.gz`: four newly compiled original bodies,
zero scoped admissions, six host bit controls, real-BTF binding controls,
1,024 separate native/eBPF KVM pairs with zero differences, and a stock rejection
for an out-of-bounds bit offset. XArray next rejects a nullable parameter read.
The legacy generated-data test also assumed eleven headers while the C++
catalog emitted twenty-two. Removing that stale count retains exact comparison
of every emitted header with its pinned kernel data; both outputs are retained.

The [P planner archive](../history/2026-10-10-p-planner-rounds.md) records defined bit scans, CMPXCHG, XADD old-value outputs and bit-string addressing in 2026-10-03–06. The [inline-assembly archive](../history/2026-10-10-p-inline-asm-rounds.md) records later signed SUB/CMP predicates, caller DF preservation across C memory intrinsics, and unlocked XADD/CMPXCHG at their actual addresses. It distinguishes 1,024-case KVM family differentials from unchanged or pending full-image gains.

The 2026-10-10 findings have separate files: [initialized array atomic spans](initialized-array-atomic-span.md) and [padding-control target layout](padding-control-target-layout.md).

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
