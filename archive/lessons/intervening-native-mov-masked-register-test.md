# A later MOV32 masked a register-fact control

A control for native 32-bit integer definitions initially executed its producer before the C branch. LLVM emitted a later MOV32 into EAX at each assembly call. The old and new compiler therefore both lifted the leaves: that comparison did not isolate the new definition rule. A matching differential can test correct code while missing the compiler change it was meant to test.

## What happened

On 2026-10-10 [13b51708](https://github.com/eunomia-bpf/ebpfos/commit/13b51708ce73fa718a3a7659ca887372a29c5662) retained both the masked control (two leaves lifted under both compilers) and the corrected control (zero under the old rule, two under the new). Moving the producer into the source call branches removed the later EAX definition. C++ MC inspection records the actual ADC/SBB/INC/DEC/NEG/NOT/IMUL/BSWAP32 definitions; NOT/NEG are C-generated and the other families use source inline assembly. [Analysis](../../experiments/p-asm-files/BATCH.md), [key CSV](../../experiments/p-asm-files/native32-20261010.csv).

The corrected control matches all 1,024 separately executed native/BPF KVM pairs; stock admits it with 49 processed instructions. LLVM 18.1.3 uses existing L1 image `286c34d8b`; stock limits stay unchanged. Thirteen host methods cover positive definitions and partial/wide negative cases. Raw `results/p-native32-20261010.tar.gz` retains `family-baseline.json`, `family-isolated-baseline.json`, `native-complete-instructions.json`, `native-isolated-instructions.json` and final `differential-isolated/` logs. Four additional original inline sites carry facts, but both affected Linux functions still stop at segmented MOV64. The 120-function assembly overlay is byte-identical; original admissions remain zero. [Complete scoped outcomes](../../experiments/p-asm-files/native32-20261010.csv).

## Root cause

The retained MC inspection identifies the intervening MOV32 as the definition seen by both versions. Inference: the control's intended source producer was assumed to remain the relevant physical-register producer after native code generation. The later write cleared the same high half without exercising the new opcode recognition. [Masked and isolated rows](../../experiments/p-asm-files/native32-20261010.csv).

## Options and trade-offs

Keeping the first fixture would retain a valid execution comparison but provide no evidence for this particular rule. Inspecting decoded definitions and comparing old/new lifting costs a small diagnostic step; placing the source producer in the call branches makes the measured dependency observable without changing Linux or the verifier. Forcing registers or editing machine bytes could isolate an instruction but would test a different calling context and add maintenance. The chosen source fixture and MC inspection test actual native effects, fitting [Design P2–P4](../../docs/design.md). Refusing unknown definitions loses coverage safely; assuming every narrow source value clears RAX would change Linux assembly semantics. This control measures values and admission, not performance or whole-image gain. [Fixture and rule patch](https://github.com/eunomia-bpf/ebpfos/commit/13b51708ce73fa718a3a7659ca887372a29c5662).

## Decision and rule location

The corrected fixture lives in [caller_register_driver.c](../archive/experiments/p-inline-asm/caller_register_driver.c); decoded register-definition facts live in [asm_caller_registers.h](../../tools/componentizer/plan/asm_caller_registers.h). [Design Compilation](../../docs/design.md) owns instruction fidelity and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution scope. Both controls and failed attempts remain evidence; the correction adds no runtime check or admission gate. [Published analysis](../../experiments/p-asm-files/BATCH.md).

## Notice it early

Inspect the last native definition reaching each assembly call, then run the control through both compiler versions. If both lift the same leaves, explain the dependency before crediting the new rule. Include nonzero high halves and partial/wide definitions so source width cannot stand in for physical-register facts. These checks follow the observed masked control and retained negative tests. [CSV](../../experiments/p-asm-files/native32-20261010.csv).

## Related lessons

[Narrow assembly inputs](narrow-asm-input-upper-register-bits.md), [native caller escapes](native-caller-address-escapes.md), [runtime snapshot dependencies](test-snapshot-runtime-fixtures.md), [zero-gain probes](zero-gain-probes.md).
