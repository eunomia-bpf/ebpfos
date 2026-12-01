# LLVM MC named full-width memory immediates differently

Supporting the short-immediate form of an x86 memory operation does not cover its full-width form. A lifter looking for an invented MC opcode spelling can leave large positive or negative immediates unsupported even when the operation itself is implemented.

## What happened

On 2026-10-04 [96e37b4d](https://github.com/eunomia-bpf/ebpfos/commit/96e37b4d) corrected `ADD32mi32` to LLVM X86 MC's `ADD32mi`, with the same correction for SUB and OR. The [whole report](https://github.com/eunomia-bpf/ebpfos/blob/96e37b4d/archive/experiments/p-planner/ADD32MI.md) identifies source immediates 512, 256, -256 and -65536 in four cut roots; the byte-immediate form had already worked. Native/lifted ADD, SUB and OR fixtures matched 100,000 seeded inputs each, and a real `kernel_fpu_begin_mask` extraction emitted the intended i32 512 update. Raw: `results/p-asm-lifter-20261004/add32mi/target-cut/`. The complete 1,031-root cut stayed 881 compiled/146 stock-admitted in nine real four-vCPU KVM batches: `irq_enter_rcu` newly compiled, while unrelated `alloc_pid` failed earlier with `Invalid no_cfi record`. Raw: `results/p-asm-lifter-20261004/add32mi/canonical-cut/`. The first four roots still had other assembly residue; no newly admitted provider ran.

## Root cause

The report identifies a mismatch between the opcode names tested by the lifter and those actually returned by MC. Inference: short-form coverage and naming symmetry were mistaken for complete operand/encoding coverage.

## Options and trade-offs

Adding another exact assembly string is cheap but repeats a narrow pattern. Binding the actual MC opcode and existing matched memory operands covers equivalent encodings with modest compiler effort; segment, provenance and alignment checks still apply. An ordinary non-LOCK source update cannot acquire stronger concurrency semantics without justification: this historical GS path used sequentially consistent atomics and its bounded differential did not prove all concurrent Linux behavior. Stock-verifier acceptance and performance remain separate. Today's compiler needs general instruction semantics and explicit unsupported cases, rather than assuming a passed small-immediate fixture covers a whole opcode family.

## Decision and rule location

The lifter used the real full-width MC names and retained operand checks. [Design Compilation and KOperations](../../docs/design.md) owns faithful machine semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest failures and stock admission. General source machine coverage remains open.

## Notice it early

Inventory actual MC opcode names from source instructions and test both encodings with signed and large immediates. Compare named affected roots, including unrelated losses, instead of assigning a net count to the new rule.
