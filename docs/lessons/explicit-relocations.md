# LLVM MC silently ignored explicit .reloc

An MC encoder that returns bytes can still have ignored an explicit relocation directive. Those bytes are not a complete source instruction binding.

## What happened

The 2026-10-05 [Q/P opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md), Preserve explicit relocations, records LLVM MC’s default `emitRelocDirective` ignoring `.reloc`. Raw `results/q-kop-explicit-reloc-20261005/` has three regression cases. The initial lesson preserves this fact and distinguishes host binding controls from the accompanying real stock load/execution attempts.

## Root cause

The default streamer hook did not retain the directive. Inference: successful encoding was treated as proof that every source directive contributed its semantics.

## Options and trade-offs

Encoding only the bare opcode is simple but changes symbol/addend behavior. Refusing unsupported relocations preserves honest compiler failure at low cost. Capturing and resolving exact relocations requires MC integration and target/link analysis, preserving fidelity and enabling stock-compatible calls where supported. It fits P1/P4; binding success alone provides no admission or performance result.

## Decision and rule location

[Design Compilation](../design.md) requires instruction lifting and kernel section interpretation; unsupported source semantics remain visible.

## Notice it early

Include `.reloc` controls and inspect emitted relocation records as well as bytes. Never count silent omission as a lifted operation.

## Related lessons

[static call bindings](static-call-bindings.md), [nontext sections](nontext-sections.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
