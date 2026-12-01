# A catalog generator was supplied as an LLVM pass plugin

A host artifact built to emit a catalog was passed to LLVM as a pass plugin,
so preparation stopped at plugin registration before BPF emission. Repairing
PIC linkage alone cannot repair that interface mismatch. The
[retained LFENCE preparation](../history/data/p-inline-lfence-20261008.tar.gz.md)
keeps this failure separate from later compiler controls and guest evidence.

## What happened

The trap was recovered and published on 2026-10-10 in
[40f7df47](https://github.com/eunomia-bpf/ebpfos/commit/40f7df47b3fb2eb2976dc95d3ff76d36c399727d).
Its October 8 evidence follows; this review does not reconstruct the missing
binary or run a new plugin check.

The October 8 [LFENCE preparation archive](../history/data/p-inline-lfence-20261008.tar.gz.md) retains `generate.cpp`, whose `main` calls `koperation_data::emitOpcodes`. The baseline, family and whole-comparison attempts passed `.build/p-lfence/bindings.so` to opt-18 and failed with `Plugin entry point not found`. The nested failed family attempt preserves its exact opt invocation. The [recovery extracts](../history/data/p-inline-lfence-20261008.tar.gz.md) retain both source and diagnostics; later frozen and verified host controls pass, while a separate timestamp control fails.

## Root cause

The saved source and missing-entry diagnostic support a host artifact-role mismatch: a command-line catalog generator does not provide LLVM's pass-plugin registration interface. The failed binary was not retained separately, so its full exported-symbol set is not reconstructed. Linking PIC objects addresses relocation requirements and does not supply the missing plugin entry point.

## Options and trade-offs

Build/invoke the generator as an executable for its catalog output, and supply the actual LLVM plugin to opt. Reusing one output filename invites role confusion; separate artifact names make the existing command readable without adding a provenance gate. A single combined binary would need both real interfaces and additional packaging work with no demonstrated benefit here.

These are historical host packaging choices, with no measured effect on
Linux fidelity, accepted bytecode or runtime performance. A successful role
repair would only allow preparation to proceed; it would not establish
source lowering or stock admission. Today's product transforms remain C++
LLVM passes and libbpf C API work under [Design P2/P4/P9](../../docs/design.md#required-properties),
with Python limited to orchestration. This lesson does not reinstate the
retired generator route or introduce an artifact-identity gate.

## Decision and rule location

The [repository evidence rule](../../CONTRIBUTING.md) separates host preparation from guest execution. Read the saved source entry point and first opt diagnostic before interpreting family output: this failure precedes BPF emission and supplies no admission or differential result. Keep the [PIC linkage trap](pic-libbpf-shared-llvm-plugin.md) separate. The generator role is understood; complete Linux compilation, stock admission and timing effects remain outside this host repair.

## Notice it early

The [October 12 CFG window family](../../experiments/p-asm-files/user-window-cfg-20261012.md)
repeated this packaging trap with `asm-files-final.so`: it was the standalone
file-lifter interface, built without `EBPFOS_ASM_BATCH_PLUGIN`, and opt reported
`Plugin entry point not found` before any guest. Selecting the existing
`asm-files-pass.so`, which exports `llvmGetPassPluginInfo`, lets the same
family proceed. Raw `results/p-user-window-cfg-20261012.tar.gz` preserves the
first attempt separately; a `.so` suffix does not establish the plugin role.

The [runtime capture repair/CSV](../../experiments/p-asm-files/runtime-capture-20261012.md)
repeats the missing `EBPFOS_ASM_BATCH_PLUGIN` definition while rebuilding the
file pass. `all-assembly.log` stops at registration; the correctly named and
configured plugin completes the catalog. No guest ran from that failed attempt.

Read the actual source interface and first failed command before replacing
link flags or attributing failure to an instruction family. A generator's
`main` and the missing plugin entry point describe different roles; a PIC
repair addresses only relocations. Preserve failed baseline, nested family
and whole-comparison invocations alongside later controls, as the
[recovered analysis](../history/data/p-inline-lfence-20261008.tar.gz.md) does.

## Related lessons

The October 12 [IDTR check/CSV](../../experiments/p-asm-files/idtr-20261012.md)
again selected the standalone `plan/koperation_bindings.cpp` generator as a
plugin, and separately omitted `EBPFOS_ASM_BATCH_PLUGIN` for the file producer.
The actual plugin is `idioms/koperation_bindings.cpp`; the file plugin needs
its registration macro. Initial failures remain under
`results/p-idtr-20261012/preparation-failure/`; neither reached KVM.

The 2026-10-12 [protected-CALL check/CSV](../../experiments/p-asm-files/protected-call-20261012.md)
repeats this host trap: compiling `asm_file_batch.cpp` as a shared library
without `EBPFOS_ASM_BATCH_PLUGIN` exports the executable interface, and opt
reports `Plugin entry point not found`. Building the same frozen source with
the plugin macro repairs registration. Raw: `results/p-protected-call-20261012/copy-bind.log`
and `asm-files-plugin-build.log`. The saved WK `build/*.so.gz` files are build
command logs, not compressed ELF plugins; treating one as a binary produces
`invalid ELF header` in `copy-optimize-first.log`. The corrected scoped recipe
loads the existing ELF products in place. Neither failed preparation ran BPF.

[PIC static-library linkage](pic-libbpf-shared-llvm-plugin.md),
[compiler snapshot layout](../../docs/dev/lessons/frozen-compiler-header-layout.md), and
[product generator boundary](product-generators.md).

The October 12 [LGDT check/CSV](../../experiments/p-asm-files/lgdt-20261012.md)
repeats the standalone binding-generator selection: `plan/koperation_bindings.cpp`
exports `main`, while `idioms/koperation_bindings.cpp` supplies the pass.
`results/p-lgdt-20261012/differential-v1/lift.log` stops at registration before
KVM; the corrected frozen plugin is retained with its build command. The
successful native/L1 family is a separate attempt, not a verdict from this
host failure.
