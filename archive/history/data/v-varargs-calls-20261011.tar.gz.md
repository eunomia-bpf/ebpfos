# v-varargs-calls-20261011.tar.gz

Recorded 2026-10-10 from `results/v-varargs-calls-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/DIRECT-VARARGS-20261011.md](../../../experiments/v-verifier/DIRECT-VARARGS-20261011.md):

> Key CSV, paired cases.
> Raw: `results/v-varargs-calls-20261011/`, compressed as
> `results/v-varargs-calls-20261011.tar.gz`. Only the touched core caller was
> compiled; WK remains the sole full run. Its `052645Z` table retains all four
> prior V repairs; the new `081925Z` compiler checkpoint still rejects `do_check`
> at `verbose` and has no admission delta yet. Nine eligibility profiles and the separate caller/body link pass; both direct and escaped
> callback host paths match in 1,032 pairs each. Original addresses, prototypes,
> source effects, unsupported calls and binding sites remain.

Recorded command/input/tool observations:

- `v-varargs-calls-20261011/host-final/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `v-varargs-calls-20261011/host-final/twice-ir.log`: !21 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-varargs-calls-20261011/host-final/late-twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-varargs-calls-20261011/verifier-reviewed-baseline-codegen.log`: error: kernel-src/kernel/bpf/verifier.c:18142:3: in function do_check i32 (ptr): 0x5b3bde28a760: i64 = GlobalAddress<ptr @verbose> 0, kernel-src/kernel/bpf/verifier.c:18142:3 @[ kernel-src/kernel/bpf/verifier.c:18178:8 @[ kernel-src/kernel/bpf/verifier.c:18274:12 @[ kernel-src/kernel/bpf/verifier.c:18433:9 ] ] ] too many arguments
- `v-varargs-calls-20261011/host-final/mismatch-link.log`: component unit ABI mismatch: shared
- `v-varargs-calls-20261011/wk-selection.json`: [0].own_body_admitted=true
- `v-varargs-calls-20261011/wk-selection.json`: [0].own_body_verdict=admitted
- `v-varargs-calls-20261011/verifier-with-byval-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-varargs-calls-20261011/verifier-candidate-codegen.log`: error: kernel-src/kernel/bpf/verifier.c:15882:17: in function do_check i32 (ptr): 0x5e7f3e08ee40: i64 = GlobalAddress<ptr @adjust_scalar_min_max_vals> 0, kernel-src/kernel/bpf/verifier.c:15882:17 @[ kernel-src/kernel/bpf/verifier.c:18220:10 @[ kernel-src/kernel/bpf/verifier.c:18433:9 ] ] pass by value not supported
- `v-varargs-calls-20261011/verifier-final-candidate-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,449 regular files and read 501 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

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

CSV extracts: [v-varargs-calls-20261011.tar.gz.001.csv](v-varargs-calls-20261011.tar.gz.001.csv), [v-varargs-calls-20261011.tar.gz.002.csv](v-varargs-calls-20261011.tar.gz.002.csv), [v-varargs-calls-20261011.tar.gz.003.csv](v-varargs-calls-20261011.tar.gz.003.csv), [v-varargs-calls-20261011.tar.gz.004.csv](v-varargs-calls-20261011.tar.gz.004.csv), [v-varargs-calls-20261011.tar.gz.005.csv](v-varargs-calls-20261011.tar.gz.005.csv).
