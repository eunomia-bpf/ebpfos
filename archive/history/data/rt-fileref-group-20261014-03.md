# rt-fileref-group-20261014-03

Recorded 2026-10-10 from `results/rt-fileref-group-20261014-03`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/fileref-group-analysis.md](../../archive/experiments/rt-component-runtime/fileref-group-analysis.md):

> - `results/rt-access-selection-20261014-01/`: deferred VMA access selection;
>   source context/global dependencies, no guest.
> - `results/rt-fileref-selection-20261014-01/`: premature assembly-stage input;
>   file-assembly header refusal, no guest.
> - `results/rt-fileref-selection-20261014-02/`: completed preparation selection,
>   canonical native selection, exact source headers and original old ABI tools.
> - `results/rt-fileref-group-20261014-01/`: extra-endif host failure, no guest.
> - `results/rt-fileref-group-20261014-02/`: host linker error, retained resume
>   script, zero-request wrong-descriptor guest and host export controls.
> - `results/rt-fileref-group-20261014-03/`: final native/compiled guests, compiler
>   records, objects/IR/contracts, BTF reports, host controls and extraction.
> - `results/rt-fileref-regression-20261014-01/`: fresh preceding component pair.

Recorded command/input/tool observations:

- `rt-fileref-group-20261014-03/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !145, globals: !390, splitDebugInlining: false, nameTableKind: None)
- `rt-fileref-group-20261014-03/component2-ir.log.gz`: !410 = distinct !DICompileUnit(language: DW_LANG_C11, file: !411, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-fileref-group-20261014-03/component2-ir.log.gz`: !412 = distinct !DICompileUnit(language: DW_LANG_C11, file: !413, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-fileref-group-20261014-03/component2-ir.log.gz`: !863 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !864}
- `rt-fileref-group-20261014-03/component2-ir.log.gz`: !1625 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1626}
- `rt-fileref-group-20261014-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-03/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-03/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-03/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-03/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-03/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-fileref-group-20261014-03/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-03/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-fileref-group-20261014-03/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-fileref-group-20261014-03/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-fileref-group-20261014-03/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-fileref-group-20261014-03/native/component-8-verifier.log.gz`: processed 670 insns (limit 1000000) max_states_per_insn 6 total_states 59 peak_states 69 mark_read 0
- `rt-fileref-group-20261014-03/native/component-5-verifier.log.gz`: processed 670 insns (limit 1000000) max_states_per_insn 6 total_states 59 peak_states 69 mark_read 0
- `rt-fileref-group-20261014-03/native/component-1-verifier.log.gz`: processed 670 insns (limit 1000000) max_states_per_insn 6 total_states 59 peak_states 69 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 252 regular files and read 168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-fileref-group-20261014-03/bindings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fileref-group-20261014-03/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fileref-group-20261014-03/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fileref-group-20261014-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fileref-group-20261014-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fileref-group-20261014-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fileref-group-20261014-03/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fileref-group-20261014-03/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

17 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-fileref-group-20261014-03.001.csv](rt-fileref-group-20261014-03.001.csv).
