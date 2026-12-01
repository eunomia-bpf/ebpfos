# v-numeric-displacement-20261010.tar.gz

Recorded 2026-10-10 from `results/v-numeric-displacement-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 2,904,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-lessons-register-and-cycle-followup.md](../../../docs/history/2026-10-10-lessons-register-and-cycle-followup.md):

> Narrowed alignment displacement is the new individual trap. 9a5feb6b preserves `ptrtoint`, narrowing and alignment arithmetic when their terminal use is a numeric GEP index with an independent pointer base. Null/reconstructed bases, source writes, atomic reads and unknown forwarding remain excluded. The original read graph is checked before callee-interface changes introduce caller-local argument stores. V analysis/CSV, raw `results/v-numeric-displacement-20261010.tar.gz`.

Recorded command/input/tool observations:

- `v-numeric-displacement-20261010/host-address/returned-described.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-numeric-displacement-20261010/host-address/returned-described.log`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-numeric-displacement-20261010/host-address-complete/returned-caller-first-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-numeric-displacement-20261010/build-packets-final.log`: tools/componentizer/idioms/address_value_arguments.h:466:37: error: no member named 'find' in 'llvm::SmallVector<unsigned int, 8>'
- `v-numeric-displacement-20261010/build-units-final.log`: tools/componentizer/whole_kernel/../idioms/address_value_arguments.h:466:37: error: no member named 'find' in 'llvm::SmallVector<unsigned int, 8>'
- `v-numeric-displacement-20261010/build-packets-final.log`: 1 error generated.
- `v-numeric-displacement-20261010.tar.gz:artifact-counts`: member_bytes=22972336
- `v-numeric-displacement-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `v-numeric-displacement-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=18

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,037 regular files and read 1,627 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-numeric-displacement-20261010.tar.gz.001.csv](v-numeric-displacement-20261010.tar.gz.001.csv), [v-numeric-displacement-20261010.tar.gz.002.csv](v-numeric-displacement-20261010.tar.gz.002.csv).
