# A catalog generator was supplied as an LLVM pass plugin

## What happened and evidence

The October 8 [LFENCE preparation archive](../history/data/p-inline-lfence-20261008.tar.gz.md) retains `generate.cpp`, whose `main` calls `koperation_data::emitOpcodes`. The baseline, family and whole-comparison attempts passed `.build/p-lfence/bindings.so` to opt-18 and failed with `Plugin entry point not found`. The nested failed family attempt preserves its exact opt invocation. The [recovery extracts](../history/data/p-inline-lfence-20261008.tar.gz.md) retain both source and diagnostics; later frozen and verified host controls pass, while a separate timestamp control fails.

## Cause and options

The saved source and missing-entry diagnostic support a host artifact-role mismatch: a command-line catalog generator does not provide LLVM's pass-plugin registration interface. The failed binary was not retained separately, so its full exported-symbol set is not reconstructed. Linking PIC objects addresses relocation requirements and does not supply the missing plugin entry point.

Build/invoke the generator as an executable for its catalog output, and supply the actual LLVM plugin to opt. Reusing one output filename invites role confusion; separate artifact names make the existing command readable without adding a provenance gate. A single combined binary would need both real interfaces and additional packaging work with no demonstrated benefit here.

## Decision and early detection

The [repository evidence rule](../../AGENTS.md) separates host preparation from guest execution. Read the saved source entry point and first opt diagnostic before interpreting family output: this failure precedes BPF emission and supplies no admission or differential result. Keep the [PIC linkage trap](pic-libbpf-shared-llvm-plugin.md) separate. The generator role is understood; complete Linux compilation, stock admission and timing effects remain outside this host repair.
