# rt-protection-layout-regression-20261014-01

Recorded 2026-10-10 from `results/rt-protection-layout-regression-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/protection-layout-analysis.md](../../archive/experiments/rt-component-runtime/protection-layout-analysis.md):

> Final layout raw output: `results/rt-protection-layout-20261014-03/`.
> Fresh code-only regression: `results/rt-protection-layout-regression-20261014-01/`.
> Both contain compressed logs, commands, full guest histories, emitted objects,
> selected IR, generated C, actual tool sources/binaries and work archives.
> Canonical IR, BTF and images are read in place; only selected modules are
> retained. The already-frozen provider is
> `results/rt-protection-selection-20261014-02/`. Completed WK reference verdicts
> come from `20261014T093522Z`, whereas the actual selected source was frozen
> from `20261014T112157Z` preparation. Fresh admission checks the actual objects;
> this is not an isolated same-input WK compiler delta.

Recorded command/input/tool observations:

- `rt-protection-layout-regression-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-protection-layout-regression-20261014-01/component2-ir.log.gz`: !10 = distinct !DICompileUnit(language: DW_LANG_C11, file: !11, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-protection-layout-regression-20261014-01/component2-ir.log.gz`: !5113 = distinct !DICompileUnit(language: DW_LANG_C11, file: !5114, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !5115, retainedTypes: !5771, globals: !6496, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-protection-layout-regression-20261014-01/component2-ir.log.gz`: !1854 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1616, file: !1569, line: 100, baseType: !1855, size: 64, offset: 128)
- `rt-protection-layout-regression-20261014-01/component2-ir.log.gz`: !6780 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !6781}
- `rt-protection-layout-regression-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/
- `rt-protection-layout-regression-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-protection-layout-regression-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-protection-layout-regression-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-protection-layout-regression-20261014-01/native/component-8-verifier.log.gz`: processed 1230 insns (limit 1000000) max_states_per_insn 5 total_states 109 peak_states 109 mark_read 0
- `rt-protection-layout-regression-20261014-01/native/component-5-verifier.log.gz`: processed 1207 insns (limit 1000000) max_states_per_insn 5 total_states 108 peak_states 108 mark_read 0
- `rt-protection-layout-regression-20261014-01/native/component-1-verifier.log.gz`: processed 1207 insns (limit 1000000) max_states_per_insn 5 total_states 108 peak_states 108 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 234 regular files and read 157 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-protection-layout-regression-20261014-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-protection-layout-regression-20261014-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-protection-layout-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-protection-layout-regression-20261014-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-protection-layout-regression-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-protection-layout-regression-20261014-01/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-protection-layout-regression-20261014-01/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-protection-layout-regression-20261014-01/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-protection-layout-regression-20261014-01.001.csv](rt-protection-layout-regression-20261014-01.001.csv), [rt-protection-layout-regression-20261014-01.002.csv](rt-protection-layout-regression-20261014-01.002.csv).
