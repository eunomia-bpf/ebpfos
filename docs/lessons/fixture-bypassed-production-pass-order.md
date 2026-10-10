# A focused copy fixture bypassed the full pass’s earlier lowering

A test of one production helper does not cover the complete compiler pass when an earlier transformation consumes the same source operation first. The helper can work while the production route never reaches it.

## What happened

The September 8 [copy execution review](https://github.com/eunomia-bpf/ebpfos/blob/4f0944fe/results/llvm-pointer-copy-execution-20260908-v69/review.md) qualified a four-vCPU KVM success: the fixture directly called lower_exact_aligned_copies, but the full pass ran the older stack-local expansion first. It demonstrated copied-pointer and integer checks with 254 JIT bytes, not full stack-copy preservation. The [v70 repair](https://github.com/eunomia-bpf/ebpfos/blob/871b83bc/results/llvm-stack-copy-preservation-20260908-v70/review.md) restored llvm.memcpy on the earlier stack-local path, shared the restoration helper and used the actual production stack lowering. Its operation.bin was byte-identical to the executed v69 fixture; the execution was reused explicitly. Raw results/llvm-pointer-copy-execution-20260908-v69/ and results/llvm-stack-copy-preservation-20260908-v70/.

The September 1 implementation already put `lower_exact_stack_local_copies` before `lower_exact_aligned_copies` in the main pass. Its stack recognizer erased accepted copies and built volatile integer pairs, so a later helper could not recover the original call on that route. The complete September 1 patches establish this ordering without claiming the later fixture had already failed then. The separate [memory-contract lesson](copy-bounds-versus-memory-contract.md) records the expansion's source-semantics limits and its retained controls; this lesson concerns which path the test actually exercised. [Stack path insertion](https://github.com/eunomia-bpf/ebpfos/commit/6d768e76a797e1a91a08886b0af92a4c3eb9814b), [later helper insertion](https://github.com/eunomia-bpf/ebpfos/commit/071ca64468197325b14f2562cda647bea4bafdf8).

## Root cause

The test entered a helper below the production pass’s transformation ordering. The independent review explicitly identifies the earlier stack path and the later repair closes it.

## Options and trade-offs

Direct helper fixtures are inexpensive and isolate a compiler rule, but need a stated scope. Exercising the full pass costs integration setup and catches consuming/reordering transformations. Reusing exact unchanged executed bytes avoids redundant KVM runs while retaining their actual provenance; it does not certify changed full images. Keeping LLVM memory intrinsics preserves source attributes and lets the backend emit code, while invented integer-copy pairs can lose pointer/access semantics. Stock admission and whole-workload performance remain separate.

## Decision and rule location

The historical stack route was repaired; allocation authority and BusyBox admission were still open. [Design P2/P4 and Measurement](../design.md) owns the real compiler route; [AGENTS.md Execution evidence](../../AGENTS.md) keeps diagnostics bounded.

## Notice it early

Run the fixture through the top-level pass and inspect which transformation consumes the operation. Compare output bytes before reusing an earlier execution result.
