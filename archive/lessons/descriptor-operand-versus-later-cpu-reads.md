# A descriptor operand did not bound later CPU table reads

A descriptor load reads a small immediate operand and publishes a table address to CPU state. Describing only that operand does not establish that the referenced table has no other observer. Using the bounded operand as a complete read summary could authorize changing stored function representations that the CPU later consumes. This obligation is explicit in the [CPU-read analysis](../archive/experiments/sc-static-calls/cpu-read-effects.md).

## What happened

On 2026-10-10, [1dc0f483](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a) added ten-byte `LIDT64m`/`LGDT64m` operand reads while retaining `unknownReads` for the published table. The C++ controls check that the bounded operand and opaque reads coexist. Descriptor stores and control-register writes retain their effects, neighboring stores remain visible, and overwritten address registers do not retain their former attributable span. [MC effect implementation](../../tools/componentizer/indirect_calls/asm_memory_effects.h), [controls](../../tools/componentizer/indirect_calls/test_asm_memory_effects.cpp).

The canonical host comparison removes two false writers while retaining all 95 calls and 93 other summaries; it does not test later hardware table consumption. Raw `results/sc-cpu-read-effects-20261010.tar.gz` retains paired flow rows and controls. LLVM 18.1.3 host verification is diagnostic only; no stock admission, KVM differential, full discovery or closed callback field was measured. [Analysis and CSV](../archive/experiments/sc-static-calls/cpu-read-effects.md).

## Root cause

The analysis needs complete observable read effects before encoding function values in storage. The descriptor's immediate ten-byte span and the subsequent CPU observer have different subjects. The missing-observer danger is a source/architecture inference captured by the conservative read rule and host assertions, not an observed corrupted table, unsafe admission or executed hardware failure. [Explicit rule and source scope](https://github.com/eunomia-bpf/ebpfos/commit/1dc0f48360f070885455e7f37774fb739d0b451a).

## Options and trade-offs

Retaining every unknown effect is simple but overstates source writes. Narrowing both reads and writes to the immediate operand is easy and may close apparent fields, but loses the published observer. Resolving the actual table, all CPU consumers and legal updates could support a more exact static contract at substantially greater compiler/OS effort; that analysis was not executed. [Current obligations](../archive/experiments/sc-static-calls/cpu-read-effects.md), [design source fields and typed bindings](../../docs/design.md).

The chosen rule narrows false writes while retaining opaque reads. It improves source-effect precision without authorizing table encodings, deleting Linux operations or weakening stock checking. The remaining uncertainty costs closure progress, not an added runtime fallback. No runtime timing or immediate admission gain is established. This fits faithful compilation and static admission under [design P2/P3/P4/P8](../../docs/design.md).

## Decision and rule location

`assemblyMemoryEffectsFromSource` in [asm_memory_effects.h](../../tools/componentizer/indirect_calls/asm_memory_effects.h) owns the operand plus opaque-read summary. [Design](../../docs/design.md) owns hardware entries, field authority and closed compiled bindings. Operand recognition supplies no pointer, representation or later-read permission; source tables and their observers remain an open compiler obligation. [Published limit](../archive/experiments/sc-static-calls/cpu-read-effects.md).

## Notice it early

For an instruction that publishes an address to hardware, distinguish immediate operand access from future accesses through that address. Inspect the final `unknownReads` summary before encoding function values, and retain negative direction/changed-register controls. A host assertion checks this compiler policy but does not execute the table consumer or prove all possible hardware observers. [Control source](../../tools/componentizer/indirect_calls/test_asm_memory_effects.cpp).

## Related lessons

[CPU versus storage writes](cpu-state-effects-versus-source-storage-writes.md), [operand versus complete call effects](operand-footprint-not-call-effects.md), [device command versus completion](device-command-versus-dma-completion.md), [observed code bits](observed-code-value-argument-abi.md).
