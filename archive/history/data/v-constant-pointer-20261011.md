# v-constant-pointer-20261011

Recorded 2026-10-10 from `results/v-constant-pointer-20261011`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v constant pointer 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-constant-pointer-20261011/host-final/recursive-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-constant-pointer-20261011/host-final/recursive-ir.log`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-constant-pointer-20261011/host-final/constant-inttoptr-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-constant-pointer-20261011/host-final/wrong-link.log`: component unit source type mismatch: __ebpfos_null_args_eight_optional_outputs_4
- `v-constant-pointer-20261011/host-final/summary.json`: linker_refuses_remaining_source_type_mismatch=true
- `v-constant-pointer-20261011/control-final-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-constant-pointer-20261011/host-final/constant-repeat-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-constant-pointer-20261011/host-final/constant-undef-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-constant-pointer-20261011/host/null-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-constant-pointer-20261011/host/repeat-ir.log`: !323 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !317, file: !4, line: 142, baseType: !20, size: 64, offset: 320)
- `v-constant-pointer-20261011/host/repeat-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 156 regular files and read 106 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-constant-pointer-20261011.001.csv](v-constant-pointer-20261011.001.csv).
