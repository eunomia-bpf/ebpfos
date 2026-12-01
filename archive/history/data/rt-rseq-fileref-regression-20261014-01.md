# rt-rseq-fileref-regression-20261014-01

Recorded 2026-10-10 from `results/rt-rseq-fileref-regression-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/rseq-entry/analysis.md](../../archive/experiments/rt-component-runtime/rseq-entry/analysis.md):

> Fresh stateful regression `results/rt-rseq-fileref-regression-20261014-01/`
> runs separate native/compiled KVM after the loader/importer changes:144
> requests/432 original calls/eight held switches/eight registration rollbacks/49
> expected refusals/zero failures per guest. All five complete histories in each
> guest match the preceding `results/rt-fileref-group-20261014-03/` run, and both
> source component executable objects remain identical. The manager executable
> object changes with the new APIs, while its verifier work remains4990
> processed instructions. That comparison is explicit in regression.csv; this
> private stateful regression does not establish live file-object routing.

Recorded command/input/tool observations:

- `rt-rseq-fileref-regression-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !145, globals: !390, splitDebugInlining: false, nameTableKind: None)
- `rt-rseq-fileref-regression-20261014-01/component2-ir.log.gz`: !410 = distinct !DICompileUnit(language: DW_LANG_C11, file: !411, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-rseq-fileref-regression-20261014-01/component2-ir.log.gz`: !412 = distinct !DICompileUnit(language: DW_LANG_C11, file: !413, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-rseq-fileref-regression-20261014-01/component2-ir.log.gz`: !863 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !864}
- `rt-rseq-fileref-regression-20261014-01/component2-ir.log.gz`: !1625 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1626}
- `rt-rseq-fileref-regression-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/runtime-compiler/identiti
- `rt-rseq-fileref-regression-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-rseq-fileref-regression-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-rseq-fileref-regression-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-rseq-fileref-regression-20261014-01/native/component-8-verifier.log.gz`: processed 670 insns (limit 1000000) max_states_per_insn 6 total_states 59 peak_states 69 mark_read 0
- `rt-rseq-fileref-regression-20261014-01/native/component-5-verifier.log.gz`: processed 670 insns (limit 1000000) max_states_per_insn 6 total_states 59 peak_states 69 mark_read 0
- `rt-rseq-fileref-regression-20261014-01/native/component-1-verifier.log.gz`: processed 670 insns (limit 1000000) max_states_per_insn 6 total_states 59 peak_states 69 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 245 regular files and read 165 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-rseq-fileref-regression-20261014-01/bindings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-fileref-regression-20261014-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-fileref-regression-20261014-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-fileref-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-fileref-regression-20261014-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-fileref-regression-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-fileref-regression-20261014-01/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-fileref-regression-20261014-01/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

17 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-rseq-fileref-regression-20261014-01.001.csv](rt-rseq-fileref-regression-20261014-01.001.csv).
