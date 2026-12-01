# v-finite-symbol-results-20261011.tar.gz

Recorded 2026-10-10 from `results/v-finite-symbol-results-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md](../../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md):

> # Finite immutable symbol results, 2026-10-11
>
> Raw: `results/v-finite-symbol-results-20261011/`, compressed as `results/v-finite-symbol-results-20261011.tar.gz`. Key data.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Finite immutable symbols/constant byte offsets/NULL → scalar result selector, decoded at direct callers; LLVM `fastcc` only | **Pending WK.** Three checked core candidates emit both baseline and candidate BPF: `e820_type_to_string`, `cattr_name`, `btf_field_type_name` | Final separate native/eBPF KVM: **8,192 pairs, zero differences** across six words; 6,001 distinct tuples; transformed `chosen` independently admitted |

Recorded command/input/tool observations:

- `v-finite-symbol-results-20261011/host-final/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !11, splitDebugInlining: false, nameTableKind: None)
- `v-finite-symbol-results-20261011/host-final/twice-ir.log`: !40 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-finite-symbol-results-20261011/host-final/relative-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !11, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-finite-symbol-results-20261011/host-final/summary.json`: mismatches=0
- `v-finite-symbol-results-20261011/host-abi/summary.json`: mismatches=0
- `v-finite-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !142
- `v-finite-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !148
- `v-finite-symbol-results-20261011/host-final/twice-ir.log`: !41 = distinct !DISubprogram(name: "mutable_result", scope: !3, file: !3, line: 12, type: !15, scopeLine: 12, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2)
- `v-finite-symbol-results-20261011/host-link/callee-ir.log`: ret i32 %symbol.result, !dbg !54
- `v-finite-symbol-results-20261011/host-link/callee-ir.log`: !29 = !DIBasicType(name: "__ebpfos_symbol_result", size: 32, encoding: DW_ATE_unsigned)
- `v-finite-symbol-results-20261011/host-link/relative-lower.log`: FINITE_SYMBOL_RESULT_ABI one_past choices=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,474 regular files and read 293 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-finite-symbol-results-20261011/snapshot/compiler/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-finite-symbol-results-20261011/snapshot/compiler/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-finite-symbol-results-20261011.tar.gz.001.csv](v-finite-symbol-results-20261011.tar.gz.001.csv), [v-finite-symbol-results-20261011.tar.gz.002.csv](v-finite-symbol-results-20261011.tar.gz.002.csv), [v-finite-symbol-results-20261011.tar.gz.003.csv](v-finite-symbol-results-20261011.tar.gz.003.csv).
