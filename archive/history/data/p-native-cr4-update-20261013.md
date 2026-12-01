# p-native-cr4-update-20261013

Recorded 2026-10-10 from `results/p-native-cr4-update-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-cr4-update-20261013.md](../../../experiments/p-asm-files/native-cr4-update-20261013.md):

> WK `184705Z`: `fpu__init_cpu_xstate` blocks **841 overlapping BusyBox closures**; P-owned admission losses **0**. All **214 declarations** processed: **157 registered / 57 unavailable**, with every unavailable entry in the key CSV. Linux bodies and verifier checks remain unchanged. The same source input gains one checked import (6→7); source and canonical checks compile in both arms.
> On image `4c2f896b38d4`, registration succeeds; the paired source load advances from ordinary `cr4_update_irqsoff` to missing caller BTF for `__tracepoint_write_msr` (image VAR 30394 exists, caller VAR absent). The canonical control retains its ordinary `__do_trace_write_msr` dependency; canonical after-arm admission was not measured. No Linux caller executes. V: next source stop is an extern binding, not a CR4 scalar access.
> Compressed raw `results/p-native-cr4-update-20261013/` retains bulk failures, fixed-input checks, actual BTF readback, corrected setup diagnostic and two owned 240-second KVM guests (power-off/reclaimed). WK handoff: `.build/p-native-cr4-update-20261013/image` and `.build/p-native-cr4-update-20261013/source-units/xstate.native.bc` before source linking. One native relink; no new KOperation or separate whole-image eBPF batch.

Recorded command/input/tool observations:

- `p-native-cr4-update-20261013/before-xstate-dis.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !3016, globals: !3455, splitDebugInlining: false, nameTableKind: None)
- `p-native-cr4-update-20261013/before-xstate-dis.log.gz`: !12345 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-cr4-update-20261013/canonical-before-xstate-dis.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !981, globals: !7814, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-cr4-update-20261013/before-xstate-dis.log.gz`: !274 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `p-native-cr4-update-20261013/before-xstate-dis.log.gz`: !275 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `p-native-cr4-update-20261013/canonical-before-xstate-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":4,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-cr4-update-20261013/before-xstate-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":3,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-cr4-update-20261013/callers.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 985237 (timeout)
- `p-native-cr4-update-20261013/registration/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-cr4-update-20261013/callers/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-cr4-update-20261013/callers/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 155 regular files and read 121 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-cr4-update-20261013.001.csv](p-native-cr4-update-20261013.001.csv).
