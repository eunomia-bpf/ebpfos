# v-mutable-symbol-results-20261011.tar.gz

Recorded 2026-10-10 from `results/v-mutable-symbol-results-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md](../../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md):

> Mutable extension raw: `results/v-mutable-symbol-results-20261011/`, compressed as `results/v-mutable-symbol-results-20261011.tar.gz`; its key rows share the adjacent CSV. WK `115921` reports `ns_tree_from_type` rejected solely at its `map_value` return, with no blocking callees/dependencies. Its eight global definitions are identical before/after lowering. The existing exclusions for public C results, runtime pointer loads, dynamic addresses, TLS and per-CPU storage remain. No pointer/write authority or source non-null fact is added. The representative observes initialized mutable cells, NULL/identity, an offset cell and a write through the decoded address. Host preparation is idempotent; matching immutable/mutable unit decoders link, missing/different decoders reject. The initial duplicate mutable storage diagnostic is retained; final unit checks bind each object to one definition. LLVM 18.1.3, separate native Linux 7.1.8 #10 and L1 Linux 7.1.8 #1 (safe `abcf8e9b6` image) were used; image hashes, source snapshots and verifier output remain raw. No actual namespace-tree execution, whole-image admission gain or separate load loop is claimed.

Recorded command/input/tool observations:

- `v-mutable-symbol-results-20261011/host-final/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !11, splitDebugInlining: false, nameTableKind: None)
- `v-mutable-symbol-results-20261011/host-final/twice-ir.log`: !47 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-mutable-symbol-results-20261011/host-final/__v_scalar_driver-unit-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-mutable-symbol-results-20261011/host-final/chosen_mutable-missing-link.log`: component unit source type mismatch: chosen_mutable
- `v-mutable-symbol-results-20261011/host-final/chosen-missing-link.log`: component unit source type mismatch: chosen
- `v-mutable-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !203
- `v-mutable-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !209
- `v-mutable-symbol-results-20261011/host-final/twice-ir.log`: ret i32 %symbol.result, !dbg !224
- `v-mutable-symbol-results-20261011/wk-readback.json`: [0].subprogram_verdicts[0].subprogram=1
- `v-mutable-symbol-results-20261011/wk-readback.json`: [0].subprogram_verdicts[0].verdict=rejected
- `v-mutable-symbol-results-20261011/wk-readback.json`: [0].verdict_cache_key=89b3a7cf2db7f000c548f058f4134cdebe91d0a5e09a0b22f8c2c51abf3d02c7

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,244 regular files and read 154 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-mutable-symbol-results-20261011/snapshot/compiler/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-mutable-symbol-results-20261011/snapshot/compiler/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-mutable-symbol-results-20261011.tar.gz.001.csv](v-mutable-symbol-results-20261011.tar.gz.001.csv), [v-mutable-symbol-results-20261011.tar.gz.002.csv](v-mutable-symbol-results-20261011.tar.gz.002.csv), [v-mutable-symbol-results-20261011.tar.gz.003.csv](v-mutable-symbol-results-20261011.tar.gz.003.csv).
