# rt-busybox-allocator-20261014-03

Recorded 2026-10-10 from `results/rt-busybox-allocator-20261014-03`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt busybox allocator 20261014 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-busybox-allocator-20261014-03/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !344, globals: !828, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-allocator-20261014-03/component2-ir.log.gz`: !873 = distinct !DICompileUnit(language: DW_LANG_C11, file: !874, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !875, retainedTypes: !940, globals: !1007, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-allocator-20261014-03/component2-ir.log.gz`: !1014 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1015, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1016, retainedTypes: !1569, globals: !6009, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-busybox-allocator-20261014-03/component2-ir.log.gz`: !1516 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-busybox-allocator-20261014-03/component2-ir.log.gz`: !1517 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-busybox-allocator-20261014-03/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-allocator-20261014-03/allocator2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-03/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocato
- `rt-busybox-allocator-20261014-03/allocator2-types.log.gz`: {"call_parameters":5,"container_argument_contracts":0,"container_relations":0,"field_accesses":30,"fixed_memory_equalities":3,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":18,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-busybox-allocator-20261014-03/native/native-pelt-observer-verifier.log.gz`: processed 57 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `rt-busybox-allocator-20261014-03/native/rt_allocator_before-verifier.log.gz`: processed 119 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `rt-busybox-allocator-20261014-03/native/rt_allocator_after-verifier.log.gz`: processed 4778 insns (limit 1000000) max_states_per_insn 17 total_states 49 peak_states 28 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 567 regular files and read 279 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-allocator-20261014-03/work/oracle-samples.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-allocator-20261014-03/work/allocator-oracle.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-allocator-20261014-03/work/compiled-guest/fs/oracle-samples.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-allocator-20261014-03/work/compiled-guest/fs/allocator-oracle.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-allocator-20261014-03/compiled/allocator-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-allocator-20261014-03/compiled/secondary-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-allocator-20261014-03/compiled/secondary-trials.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-allocator-20261014-03/compiled/operations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

35 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-allocator-20261014-03.001.csv](rt-busybox-allocator-20261014-03.001.csv), [rt-busybox-allocator-20261014-03.002.csv](rt-busybox-allocator-20261014-03.002.csv).
