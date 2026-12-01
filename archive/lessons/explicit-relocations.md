# LLVM MC silently ignored explicit .reloc

An MC encoder that returns bytes can still have ignored an explicit relocation directive. Those bytes are not a complete source instruction binding. [Observed source and repair](https://github.com/eunomia-bpf/ebpfos/commit/2671db4e5bfe5a23e410f140ba9e92bddc42cddd).

## What happened

At 09:28 UTC on October 5, [2671db4e5](https://github.com/eunomia-bpf/ebpfos/commit/2671db4e5bfe5a23e410f140ba9e92bddc42cddd) records `rdtsc; .reloc 0, R_X86_64_16, target` accepted as concrete RDTSC although an ordinary LLVM MC object records a relocation across its two bytes. Instruction-operand fixup checks missed this separate directive callback. The C++ streamer marked `emitRelocDirective` unresolved; controls with the directive before the instruction, after it, and after literal bytes failed on the old plugin and passed after repair. The report records 22 passing host tests and sixteen identical canonical data files, including 4,659 intrinsic rows. Raw: `results/q-kop-explicit-reloc-20261005/`. [Whole dated record](https://github.com/eunomia-bpf/ebpfos/blob/2671db4e5bfe/archive/experiments/p-planner/kop-opcodes/STATUS.md), [binding manual](https://github.com/eunomia-bpf/ebpfos/blob/2671db4e5bfe/tools/componentizer/plan/koperation-data.md).

That record distinguishes two four-vCPU KVM runs with LLVM 18.1.3: the matching canonical image admitted the fixture but returned test-run -524 before execution because CONFIG_NET was disabled; the retained test-enabled Linux 7.1.8+ image admitted it and completed 64 executions, sixteen per CPU. The scalar cache-pointer control remained rejected at -13. No full codegen/admission/composed census was repeated and no additional root was established. Those are historical fixture results, not execution of the rejected relocation stream or a new run by this history workstream. [Whole dated record](https://github.com/eunomia-bpf/ebpfos/blob/2671db4e5bfe/archive/experiments/p-planner/kop-opcodes/STATUS.md), [test-run configuration lesson](test-run-not-execution.md).

## Root cause

The default streamer hook discarded the directive rather than turning it into an instruction-operand fixup. Inference: checking those fixups alone was treated as complete source consumption. [Encoder repair](https://github.com/eunomia-bpf/ebpfos/commit/2671db4e5bfe5a23e410f140ba9e92bddc42cddd).

## Options and trade-offs

Encoding only the bare opcode is simple but changes symbol/addend behavior. Refusing unsupported relocations preserves honest compiler failure at low cost. Capturing and resolving exact relocations requires MC integration and target/link analysis, preserving Linux fidelity and enabling stock-compatible calls where supported. It fits P1/P4; binding success alone supplies no admission or performance result. No runtime speed comparison was recorded. [Encoder repair and measured scope](https://github.com/eunomia-bpf/ebpfos/commit/2671db4e5bfe5a23e410f140ba9e92bddc42cddd).

## Decision and rule location

The observed silent omission was repaired in the C++ MC streamer. [Design Compilation](../../docs/design.md) requires instruction lifting and kernel section interpretation; resolving every required symbolic relocation remains **open**. The historical refusal changes no stock-verifier rule. [Encoder repair](https://github.com/eunomia-bpf/ebpfos/commit/2671db4e5bfe5a23e410f140ba9e92bddc42cddd).

## Notice it early

Include `.reloc` controls and inspect relocation records as well as bytes. Test the directive before and after an opcode and after literal bytes; instruction-operand fixup tests alone miss the separate callback. Never count silent omission as a lifted operation. [Original three controls](https://github.com/eunomia-bpf/ebpfos/commit/2671db4e5bfe5a23e410f140ba9e92bddc42cddd).

## Related lessons

[Static call bindings](static-call-bindings.md), [nontext sections](nontext-sections.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
