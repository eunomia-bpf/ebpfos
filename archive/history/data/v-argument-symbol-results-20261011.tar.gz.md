# v-argument-symbol-results-20261011.tar.gz

Recorded 2026-10-10 from `results/v-argument-symbol-results-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md](../../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md):

> Argument extension raw: `results/v-argument-symbol-results-20261011/`, compressed as `results/v-argument-symbol-results-20261011.tar.gz`; adjacent CSV records its data. WK `115921` rejects `scalar_reg_for_stack` only at its `map_value` result, with no blocking callees/dependencies. The decoder records exact argument indices (`A1;11:unbound_reg:0;N;`) and reuses actual pointers; it supplies no extent, trust, lifetime, non-null or write fact. Formal/call-site copied storage (`byval`, `sret`, `inalloca`, `preallocated`) is excluded. Host checks retain nine separate-unit matching/missing/different-decoder outcomes and compare complete preparation against unchanged source.

Recorded command/input/tool observations:

- `v-argument-symbol-results-20261011/host-final/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !11, splitDebugInlining: false, nameTableKind: None)
- `v-argument-symbol-results-20261011/host-final/twice-ir.log`: !47 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-argument-symbol-results-20261011/host-final/__v_scalar_driver-unit-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-argument-symbol-results-20261011/host-final/chosen_mutable-missing-link.log`: component unit source type mismatch: chosen_mutable
- `v-argument-symbol-results-20261011/host-final/chosen-missing-link.log`: component unit source type mismatch: chosen
- `v-argument-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !240
- `v-argument-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !246
- `v-argument-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !261
- `v-argument-symbol-results-20261011/host-final-verified/relative-lower.log`: FINITE_SYMBOL_RESULT_ABI chosen_argument choices=4
- `v-argument-symbol-results-20261011/host-final-verified/chosen_mutable-different-order-link.log`: component unit source type mismatch: chosen_mutable
- `v-argument-symbol-results-20261011/host-final-verified/chosen-different-order-link.log`: component unit source type mismatch: chosen

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 587 regular files and read 336 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-argument-symbol-results-20261011.tar.gz.001.csv](v-argument-symbol-results-20261011.tar.gz.001.csv).
