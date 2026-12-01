# p-native-xcr-debug-20261013

Recorded 2026-10-10 from `results/p-native-xcr-debug-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-xcr-debug-20261013.md](../../../experiments/p-asm-files/native-xcr-debug-20261013.md):

> Before selection, completed WK `184705Z` ranks `hw_breakpoint_restore`, `copy_fpstate_to_sigframe` and `fpu__init_cpu_xstate` at **841 overlapping BusyBox closures each**; P-owned admission losses **0**. All **213 declarations** are processed: **156 registered / 57 unavailable**, individually listed in the key CSV. Original Linux header bodies/ABIs are unchanged; source caller imports 8→16, canonical 5→7, no compilation losses. Signal-copy retains its other stops; canonical debug-register reconstruction remains unbound.
> Registration succeeds in image `c7a04cb694ad`. Actual emitted-caller loads still stop: debug restore requires registered existing `bpf_ebpfos_kop_percpu_area_read64` (U); xstate init requires the original `cr4_update_irqsoff` dependency, whose image BTF exists but is not in the native set (P/V next bulk). Neither Linux caller executes; no new lifting, KOperation or verifier change.
> Compressed raw `results/p-native-xcr-debug-20261013/` retains selection/failures, original-source and canonical checks, BTF readback, native-link commands and two owned 240-second KVM guests (power-off/reclaimed). WK handoff: `.build/p-native-xcr-debug-20261013/image` and same-config original source units under `.build/p-native-xcr-debug-20261013/source-units/` before source linking. One new native image; no separate whole-image eBPF batch.

Recorded command/input/tool observations:

- `p-native-xcr-debug-20261013/before-xstate-dis.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !3016, globals: !3455, splitDebugInlining: false, nameTableKind: None)
- `p-native-xcr-debug-20261013/before-xstate-dis.log.gz`: !12345 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-xcr-debug-20261013/canonical-before-xstate-dis.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !981, globals: !7814, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-xcr-debug-20261013/after-signal-assembly-requirements.log.gz`: error: unlowered x86 assembly: opcode=MOV64ri; runtime-constant patch site requires captured-value binding: runtime_ptr_USER_PTR_MAX in copy_fpstate_to_sigframe
- `p-native-xcr-debug-20261013/bulk-selection.log.gz`: "status": "failed"
- `p-native-xcr-debug-20261013/canonical-before-xstate-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":4,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-xcr-debug-20261013/before-xstate-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":3,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-xcr-debug-20261013/registration/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-xcr-debug-20261013/callers/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-xcr-debug-20261013/callers/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 270 regular files and read 211 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-xcr-debug-20261013.001.csv](p-native-xcr-debug-20261013.001.csv), [p-native-xcr-debug-20261013.002.csv](p-native-xcr-debug-20261013.002.csv).
