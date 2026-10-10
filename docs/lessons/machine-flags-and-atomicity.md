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

The complete [September 8 C++ atomic lowering](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tools/component-gen/atomic_pointer_lowering.inc) specifies how the narrow condition is preserved: a volatile sequentially consistent i32 `atomicrmw` returns the **old** word, then ordinary wrapping i32 add/sub reconstructs the new word used by the condition. Zero uses equality with zero; sign uses `icmp slt i32` against zero and is extended to the source i8 result. No signed no-wrap promise is added. `add32`/`sub32` have no source return; the zero/sign forms retain their separate returned observation. Reading the stored word again would permit an intervening writer to change the condition's subject, whereas computing from this RMW's old value ties the flag to the same update. That last comparison is an inferred concurrency reason for the implementation, not a recorded contended execution.

The whole [host fixture](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tests/atomic-source-lowering/test_atomic_source.py) compiles the transformed LLVM into a native shared library and checks all four modes over six input pairs. In its sign cases, `0 + 0xffffffff` gives a negative wrapped word, while `0x80000000 + 0x80000000` wraps to zero and gives sign false. The expected-value assertions model wrapped bits; this is not a separately compiled native-assembly differential. The same fixture removes the alignment fact and expects zero of four calls to lower. It also changes the descriptor's sign output (`@ccs`) to overflow (`@cco`) **and recomputes the constraint digest**; the other three modes lower while that call remains. A valid digest thus does not establish that a different condition output has the supported semantics. [Exact descriptor matcher](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tools/component-gen/atomic_source_lowering.py).

The [generated guest input and transformed IR](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/results/llvm-source-atomic-execution-20260908-v78/transformed.ll) retain nine added 32-bit calls plus the five earlier atomic calls. The [guest consumer](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tests/atomic-source-lowering/guest.c) runs one finite sequential `BPF_PROG_TEST_RUN` on an ARRAY-map value, checks return 1, final 64-bit words 9/7 and all remaining words unchanged. Four online CPUs in the [complete serial stream](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/results/llvm-source-atomic-execution-20260908-v78/stdout.txt) describe the VM, not four simultaneous atomic workers. The serial identifies modified Linux `7.1.8+` with the historical native runtime. The [identity file](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/results/llvm-source-atomic-execution-20260908-v78/identity.txt) records operation, consumer, image and configuration hashes, without a kernel revision. Reported 125 processed instructions are verifier work, and 383 bytes are JIT output; neither is a throughput comparison or admission of the 23 affected real functions.

On 2026-10-10 LLVM MC marked port IO as having unmodeled effects. The DF analysis consequently lost a clear DF after scalar OUT, retaining all six later INS/OUTS sites in the first host build. The opcode rule now preserves the incoming DF fact across IN/OUT and INS/OUTS; it supplies no missing instruction descriptor and cannot turn set/unknown DF into clear. Host controls exercise both distinctions. The six instruction operations use fixed-width typed memory proofs, while REP and source index/count updates are compiled IR. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`: `direction-before/`, final host tests, 1,024 matching KVM pairs and the rejected four-byte INSL access to a one-byte stack buffer. Original-kernel admission gain remains zero.

The separate [opcode-only cluster lesson](opcode-only-clusters-lost-lock-prefix.md) records the 2026-10-10 `db2806d9` applicability error: all nineteen XOR first failures were locked, so the passing unlocked fixture reached none. Prefix-aware diagnostics preserve the actual atomic storage/result obligation without changing code generation. [Analysis and CSV](../../experiments/p-asm-files/BATCH.md).

## Root cause

On 2026-10-10 extracted fastcc callee declarations dropped their C debug
calling-convention evidence. The source DF analysis consequently forgot an
already-clear flag after ordinary C calls. Recording that proved source ABI
before extraction restores one site in four of eight queried Linux bodies;
unknown/set DF, naked entries and register conventions still refuse. The four
scoped backend checks remain blocked by actual register-ABI targets/CPU storage.
[Analysis/CSV](../../experiments/p-asm-files/BATCH.md), raw
`results/p-source-df-20261010.tar.gz`, retain matched readers, the before/after
queries, eight extraction controls, 43 DF controls and 1,024 separate KVM CALL
family matches. The existing empty-discard-section test had a stale refusal
expectation: decoded executable bytes contain no DF-changing instruction.
Its failed expectation and corrected positive control are retained. No original
body executes and no image admission gain is attributed to this repair.

Inference: modeling only the destination register missed architectural state that subsequent source instructions observe. LOCK and unlocked forms also have different concurrency guarantees.

## Options and trade-offs

Value-only rules are cheap but not Linux-equivalent. Over-strengthening every memory RMW to an atomic can add cost and obscure context guarantees. Complete register/flags/address semantics plus exact supported KOperations takes more effort and fits P1/P4. Stock acceptance is necessary but does not prove SMP ordering; family differentials need flags and neighboring bytes, with separate concurrency controls.

For these supported locked 32-bit forms, reconstructing only the observed zero/sign result from the atomic's old word preserves the narrow value and observation with ordinary IR plus the real atomic operation. Widening before testing or assuming signed no-overflow can change the source condition; replacing an unsupported overflow-output form with a sign-output rule would lose another observation. Keeping unsupported calls in the closure costs further lifting/admission work. The source matcher and minimum four-byte alignment are compiler preconditions, not proofs of ownership or successful allocation. No performance cost of this reconstruction was measured. Today [Compilation/P1–P4](../design.md) places exact instruction recognition in the C++ LLVM/MC lifter; the retired Python descriptor generator is not a product requirement. [Source rule and retained boundary tests](https://github.com/eunomia-bpf/ebpfos/commit/b15b57c6c66c6010f04bbc8aac7b06665c52b823).

For the extracted-declaration recurrence, preserving a proved source C DF
contract before debug scopes disappear costs one compiler attribute and shared
C++ recognition. Treating every LLVM fastcc declaration as ordinary C would
invent entry state; retaining no fact would keep the four avoidable lifting
barriers. [The selected patch](https://github.com/eunomia-bpf/ebpfos/commit/d30b6265545e281a02a132792e5330dd6a179c2e)
excludes naked and register-ABI functions and does not clear unknown/set DF.
It proves neither physical argument registers nor memory permission. The
1,024 CALL-family matches exercise a representative, while the four original
Linux units still stop before stock loading; the leading `_copy_from_user`
hub still needs STAC/user-access context. No stock gain or speed measurement
belongs to this metadata repair. [Source DF results and CSV](../../experiments/p-asm-files/BATCH.md).

## Decision and rule location

[Design P1/P4](../design.md) requires per-instruction semantics and original ordering. [Per-CPU idiom](../idioms/per-cpu-pointers.md) preserves width, volatility and atomicity.

## Notice it early

List all read/written registers, flags and bytes, plus atomic/context requirements. Test failure paths, overflow and packed or unaligned operands. Include cases where the sign flag and overflow flag differ, and verify that a refused descriptor leaves its source call present. Count actual concurrent callers separately from VM vCPUs. The [retained tests and guest](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tests/atomic-source-lowering/test_atomic_source.py) supply expected-value and refusal evidence; concurrent flag/result validation remains an unexecuted extension of this historical fixture.

## Related lessons

[llvm fence](llvm-fence.md), [execution context](execution-context.md), [assembly stack and vectors](assembly-stack-and-vectors.md).
