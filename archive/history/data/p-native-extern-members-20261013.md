# p-native-extern-members-20261013

Recorded 2026-10-10 from `results/p-native-extern-members-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-extern-members-20261013.md](../../../experiments/p-asm-files/native-extern-members-20261013.md):

> WK `184705Z`: `fpu__init_cpu_xstate` blocks **841 overlapping BusyBox closures**, P-owned losses **0**. The shared read-use check accepts only constant-offset scalar loads with matching enclosing field layouts; pointer reads, escapes, writes, atomic/dynamic/cross-field reads require the existing full-graph metadata path and receive no new import. **21 new / 33 existing host controls** pass; the same original source body and seven native imports compile in both arms. Key CSV.
> Same image `4c2f896b38d4`: caller VAR absent→75, image VAR 30394 unchanged. Paired source loads advance from `__tracepoint_write_msr` metadata to the real `do_trace_write_msr` dependency, still before verifier checking; no caller executes or newly admits. SC/V: compile the real trace callee/dispatch; canonical WK lists its trace counterpart on the same 841-path class. No new native registration, lifting, KOperation or verifier change.
> Compressed raw `results/p-native-extern-members-20261013/` retains complete compiler baseline plus header changes, plugins, source input, controls, actual object/image readback and the owned 240-second KVM guest (power-off halted; host reclaimed). WK handoff: `.build/p-native-extern-members-20261013/source-unit/native.bc` before source linking; no separate whole-image batch.

Recorded command/input/tool observations:

- `p-native-extern-members-20261013/before-xstate-dis.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !3016, globals: !3455, splitDebugInlining: false, nameTableKind: None)
- `p-native-extern-members-20261013/before-xstate-dis.log.gz`: !12345 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-extern-members-20261013/after-xstate-dis.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !3016, globals: !3455, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-extern-members-20261013/before-xstate-dis.log.gz`: !274 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `p-native-extern-members-20261013/before-xstate-dis.log.gz`: !275 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `p-native-extern-members-20261013/before-xstate-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":3,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-extern-members-20261013/before-xstate-dis.log.gz`: !12 = !DIFile(filename: "source/include/linux/panic.h", directory: "/var/tmp/sc-native-inline-cr4-20261012", checksumkind: CSK_MD5, checksum: "e0f113522c17c0e5b27bc05863c25545")
- `p-native-extern-members-20261013/before-xstate-dis.log.gz`: !141 = !DIEnumerator(name: "SPEC_STORE_BYPASS_NONE", value: 0)
- `p-native-extern-members-20261013/read-controls.log.gz`: real_definition PASS
- `p-native-extern-members-20261013/callers/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-extern-members-20261013/callers/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 83 regular files and read 59 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-extern-members-20261013.001.csv](p-native-extern-members-20261013.001.csv).
