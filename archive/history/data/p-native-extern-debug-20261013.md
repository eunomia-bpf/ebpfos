# p-native-extern-debug-20261013

Recorded 2026-10-10 from `results/p-native-extern-debug-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native extern debug 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-extern-debug-20261013/command.txt.gz`: clang-18 -nostdinc -I/var/tmp/sc-native-inline-cr4-20261012/source/arch/x86/include -I./arch/x86/include/generated -I/var/tmp/sc-native-inline-cr4-20261012/source/include -I./include -I/var/tmp/sc-native-inline-cr4-20261012/source/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/var/tmp/sc-native-inline-cr4-20261012/source/include/uapi -I./include/generated/uapi -include /var/tmp/sc-native-inline-cr4-20261012/source/include/linux/compiler-version.h -include /var/tmp/sc-native-inline-cr4-20261012/source/include/linux/kconfig.h -includ
- `p-native-extern-debug-20261013/controls-first.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-extern-debug-20261013/candidate-types.so -passes=ebpfos-native-global-declarations,verify /tmp/native-global-declarations-udshvkr4/scalar.bc -o /tmp/native-global-declarations-udshvkr4/scalar-after.bc

Observed results (source statements, including failed attempts):

- `p-native-extern-debug-20261013/controls-first.log.gz`: AssertionError: LLVM ERROR: BTF and LLVM pointer storage sizes differ
- `p-native-extern-debug-20261013/read-controls.log.gz`: member_name_mismatch PASS
- `p-native-extern-debug-20261013/before-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":4,"prototypes":0,"read_chain_loads":4,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-extern-debug-20261013/controls-first.log.gz`: assert not result.returncode, result.stdout + result.stderr
- `p-native-extern-debug-20261013/read-controls.log.gz`: pointer_union_view PASS
- `p-native-extern-debug-20261013/read-controls.log.gz`: bitfield_cell PASS
- `p-native-extern-debug-20261013/read-controls.log.gz`: real_definition PASS

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 43 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-extern-debug-20261013.001.csv](p-native-extern-debug-20261013.001.csv).
