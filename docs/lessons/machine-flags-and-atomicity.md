# Instruction values alone did not preserve machine effects

An instruction can return the expected integer while changing carry, overflow, direction flag or atomicity incorrectly. These effects drive later Linux control flow and memory access.

## What happened

The 2026-10-10 random-instruction work has separate records for [independent hardware observations](random-instruction-differential.md) and [zero failure-path coverage](random-failure-unobserved.md). Its MC rules bind data and carry, retain condition outputs and stock memory bounds, and keep matched-image compilation distinct from admission.

The 2026-10-10 XArray failures have separate records:
[unlocked old-bit results](unlocked-bit-carry-contract.md) and
[the stale catalog-count assertion](catalog-header-count-assumption.md).

The [P planner archive](../history/2026-10-10-p-planner-rounds.md) records defined bit scans, CMPXCHG, XADD old-value outputs and bit-string addressing in 2026-10-03–06. The [inline-assembly archive](../history/2026-10-10-p-inline-asm-rounds.md) records later signed SUB/CMP predicates, caller DF preservation across C memory intrinsics, and unlocked XADD/CMPXCHG at their actual addresses. It distinguishes 1,024-case KVM family differentials from unchanged or pending full-image gains.

The 2026-10-10 findings have separate files: [initialized array atomic spans](initialized-array-atomic-span.md) and [padding-control target layout](padding-control-target-layout.md).

On 2026-10-03, [c8bd1c71](https://github.com/eunomia-bpf/ebpfos/commit/c8bd1c71) records a 64-bit `*ri8` lifting bug surviving a differential corpus restricted to 32-bit registers and immediates. Extending the host corpus to all 39 claimed forms covered 64-bit SUB/OR/XOR, negative immediates and `bsfq`; 100,000 inputs per form then matched the native oracle. This is a repaired instruction-width defect and a coverage lesson, not 39 stock admissions or a KVM execution claim. Test accepted operand forms and immediate sign extension, rather than one representative mnemonic alone.

The [September 8 source-atomic record](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6/results/llvm-source-atomic-execution-20260908-v78/README.md) used wrapping i32 add/sub without no-wrap flags, tested zero on the wrapped result and sign on bit 31, and retained identical operands and alignment. Four-vCPU KVM exercised fourteen operations, including 0x7fffffff+1: 125 verifier instructions processed, 383 JIT bytes, return 1 and map words 9/7. Actual lowering covered 41 operations in 23 functions while 49 of 90 candidate calls remained opaque because alignment was unproved. The [per-CPU record](https://github.com/eunomia-bpf/ebpfos/blob/1f9912e0/results/canonical-percpu-rmw-boundaries-20260908/review.md) replaced time-helper projections with 264 real inc/dec effects and executed eight 32/64-bit boundary cases, checking neighboring words and all untouched bytes. These sequential diagnostic operations establish neither concurrent ownership nor faithful general unlocked-RMW behavior; their full compiler still rejected current_task’s loaded scalar. Preserving return/flag/width/effects is separate from granting pointer authority or proving SMP ordering.

On 2026-10-10 LLVM MC marked port IO as having unmodeled effects. The DF analysis consequently lost a clear DF after scalar OUT, retaining all six later INS/OUTS sites in the first host build. The opcode rule now preserves the incoming DF fact across IN/OUT and INS/OUTS; it supplies no missing instruction descriptor and cannot turn set/unknown DF into clear. Host controls exercise both distinctions. The six instruction operations use fixed-width typed memory proofs, while REP and source index/count updates are compiled IR. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`: `direction-before/`, final host tests, 1,024 matching KVM pairs and the rejected four-byte INSL access to a one-byte stack buffer. Original-kernel admission gain remains zero.

On 2026-10-10 the completed WK table called 19 failures XOR8mi/mr, but their actual MC instructions had LOCK prefixes and sign-flag outputs. An unlocked-XOR candidate therefore addressed none of those first failures; it was withheld despite 1,024 matching local native/BPF KVM pairs and two stock footprint rejections. The scoped C++ inspection found matching LOCK-prefixed sites in all 109 OR/AND/XOR8 originals (61/29/19). Failure diagnostics now retain the MC prefix and assign the atomic storage/result obligation to U, leaving code generation unchanged. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-memory-xor-20261010.tar.gz`, the selected source, 36 MC prefix controls, 50 report tests and the withheld patches. An opcode-only frequency table cannot determine atomicity or predict which source sites an unprefixed rule reaches.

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
