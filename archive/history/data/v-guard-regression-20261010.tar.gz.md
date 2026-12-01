# v-guard-regression-20261010.tar.gz

Recorded 2026-10-10 from `results/v-guard-regression-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 7,249,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-lessons-memory-and-mappings-followup.md](../../../docs/history/2026-10-10-lessons-memory-and-mappings-followup.md):

> The checked-index-copy lesson now owns the real source recurrence rather than leaving it as a second detailed trap in scalar entry extension. 3aa53b3a restores independent admission of `inat_get_avx_attribute`, whose WK `035509` baseline rejects offset **8,160** into a **1,024-byte** table. Boolean branch splitting, wider comparisons and a scalar-buffer word load/truncation all fail. Loading the existing buffer directly at source width keeps comparison/index uses on the same value: **65 emitted / 66 processed instructions** versus the rejected 66-instruction baseline. Direct and freshly prepared source-width trials pass. All failures remain in analysis/CSV, raw `results/v-guard-regression-20261010.tar.gz`.

Recorded command/input/tool observations:

- `v-guard-regression-20261010/codegen-trace.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-guard-regression-20261010/host/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `v-guard-regression-20261010/host/ir.log`: !21 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-guard-regression-20261010/build-tail.log`: tools/componentizer/idioms/scalar_index_arguments.h:58:43: error: cannot initialize a parameter of type 'Attribute::AttrKind' with an lvalue of type 'const char[25]'
- `v-guard-regression-20261010/build-units-tail.log`: tools/componentizer/whole_kernel/../idioms/scalar_index_arguments.h:58:43: error: cannot initialize a parameter of type 'Attribute::AttrKind' with an lvalue of type 'const char[25]'
- `v-guard-regression-20261010/build-tail.log`: 1 error generated.
- `v-guard-regression-20261010.tar.gz:artifact-counts`: member_bytes=23692067
- `v-guard-regression-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=27
- `v-guard-regression-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=23

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,007 regular files and read 517 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-guard-regression-20261010.tar.gz.001.csv](v-guard-regression-20261010.tar.gz.001.csv).
