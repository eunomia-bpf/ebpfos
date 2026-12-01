# v-varargs-calls-20261011

Recorded 2026-10-10 from `results/v-varargs-calls-20261011`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v varargs calls 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-varargs-calls-20261011/host/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `v-varargs-calls-20261011/host/twice-ir.log`: !21 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-varargs-calls-20261011/host/late-twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-varargs-calls-20261011/verifier-with-byval-baseline-codegen.log`: error: kernel-src/kernel/bpf/verifier.c:18142:3: in function do_check i32 (ptr): 0x6024a58a9a50: i64 = GlobalAddress<ptr @verbose> 0, kernel-src/kernel/bpf/verifier.c:18142:3 @[ kernel-src/kernel/bpf/verifier.c:18178:8 @[ kernel-src/kernel/bpf/verifier.c:18274:12 @[ kernel-src/kernel/bpf/verifier.c:18433:9 ] ] ] too many arguments
- `v-varargs-calls-20261011/verifier-baseline-codegen.log`: error: kernel-src/kernel/bpf/verifier.c:18142:3: in function do_check i32 (ptr): 0x64829fab2bf0: i64 = GlobalAddress<ptr @verbose> 0, kernel-src/kernel/bpf/verifier.c:18142:3 @[ kernel-src/kernel/bpf/verifier.c:18178:8 @[ kernel-src/kernel/bpf/verifier.c:18274:12 @[ kernel-src/kernel/bpf/verifier.c:18433:9 ] ] ] too many arguments
- `v-varargs-calls-20261011/verifier-baseline-codegen.log`: error: kernel-src/kernel/bpf/verifier.c:15882:17: in function do_check i32 (ptr): 0x64829faeb770: i64 = GlobalAddress<ptr @adjust_scalar_min_max_vals> 0, kernel-src/kernel/bpf/verifier.c:15882:17 @[ kernel-src/kernel/bpf/verifier.c:18220:10 @[ kernel-src/kernel/bpf/verifier.c:18433:9 ] ] pass by value not supported
- `v-varargs-calls-20261011/compiler/tools/componentizer/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `v-varargs-calls-20261011/compiler/tools/componentizer/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `v-varargs-calls-20261011/compiler/tools/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,810 regular files and read 189 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-varargs-calls-20261011/baseline-compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-varargs-calls-20261011/baseline-compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-varargs-calls-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-varargs-calls-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-varargs-calls-20261011.001.csv](v-varargs-calls-20261011.001.csv), [v-varargs-calls-20261011.002.csv](v-varargs-calls-20261011.002.csv), [v-varargs-calls-20261011.003.csv](v-varargs-calls-20261011.003.csv), [v-varargs-calls-20261011.004.csv](v-varargs-calls-20261011.004.csv).
