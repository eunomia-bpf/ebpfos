# A call's argument registers were declared read-only

An embedded BPF call overwrites R1–R5. Declaring its argument registers only as inline-assembly inputs lets LLVM assume their values survive and keep unrelated live values there across the call.

## What happened

On 2026-10-03 [b1db47dd](https://github.com/eunomia-bpf/ebpfos/commit/b1db47dd) tied each KOperation argument to an unused output and declared the remaining argument registers clobbered. The [whole register-contract record](https://github.com/eunomia-bpf/ebpfos/blob/b1db47dd/experiments/p-planner/BUSYBOX-KOP-ARG-CLOBBERS.md) contrasts an LLVM 18 fixture using live R2 after the old call with corrected code saving that value in R6 first. Raw: `results/p-kop-arg-clobber-20261003/fixture/`. A paired complete 993-root round remained 225 compiled/76 stock-admitted in six real four-vCPU KVM batches, with no gained or lost verdicts. Raw: `results/p-kop-arg-clobber-20261003/full/`. Those loads did not establish execution of the copied Linux bodies or composed replacement.

## Root cause

The record directly identifies an incomplete inline-assembly register contract. Inference: LLVM allocation obeyed the declared read-only inputs while the actual call invalidated those registers.

## Options and trade-offs

Read-only inputs are simple and incorrect for a clobbering call. Tied outputs and explicit remaining clobbers let LLVM save genuinely live values at register-allocation and possible spill cost. Manually reserving registers everywhere wastes resources and still needs an exact call convention; repairing emitted bytecode would conceal the compiler bug. Preserving Linux values requires the compiler contract to describe the actual machine effect, followed by unchanged stock verification. Today's single-instruction KOperations still need faithful operands/clobbers; the native effect wrappers used then are retired. Unchanged admission totals do not excuse wrong emitted code, and this fixture measured no performance benefit.

## Decision and rule location

The generic lowering described all argument-register clobbers. [Design Compilation and KOperations](../design.md) owns faithful machine lowering; [AGENTS.md Safety invariant](../../AGENTS.md) forbids bytecode repairs that hide structure or weakened verifier rules. General closure-complete source execution remains open.

## Notice it early

Keep a value live in an argument register across a generated call and inspect the emitted use afterwards. Verify the full call convention, including non-argument clobbers, rather than only the callee's scalar prototype.
