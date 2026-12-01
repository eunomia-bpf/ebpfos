# rt-signal-group-20261014-03

Recorded 2026-10-10 from `results/rt-signal-group-20261014-03`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/signal-group-analysis.md](../../archive/experiments/rt-component-runtime/signal-group-analysis.md):

> The final pair is `results/rt-signal-group-20261014-03/`, on Linux 7.1.8 with
> LLVM 18.1.3 and the published L1 generic typed-store/global-contract checker.
> Image SHA-256 is
> `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
> Actual component/runtime compiler suites, ordered recipes, libbpf identity,
> objects, tools and complete logs are retained. Neither guest substitutes a
> native function for the compiled execution arm. Native source runs separately.

Recorded command/input/tool observations:

- `rt-signal-group-20261014-03/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !743, globals: !1623, splitDebugInlining: false, nameTableKind: None)
- `rt-signal-group-20261014-03/component2-ir.log.gz`: !1639 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1640, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-signal-group-20261014-03/component2-ir.log.gz`: !1641 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1642, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-signal-group-20261014-03/component2-ir.log.gz`: !1905 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !1906}
- `rt-signal-group-20261014-03/component2-ir.log.gz`: !2667 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !2668}
- `rt-signal-group-20261014-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-signal-group-20261014-03/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-group-20261014-03/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-group-20261014-03/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-group-20261014-03/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-group-20261014-03/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/resul
- `rt-signal-group-20261014-03/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-signal-group-20261014-03/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-signal-group-20261014-03/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-signal-group-20261014-03/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-signal-group-20261014-03/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-signal-group-20261014-03/native/component-8-verifier.log.gz`: processed 960 insns (limit 1000000) max_states_per_insn 5 total_states 71 peak_states 71 mark_read 0
- `rt-signal-group-20261014-03/native/component-5-verifier.log.gz`: processed 959 insns (limit 1000000) max_states_per_insn 5 total_states 71 peak_states 71 mark_read 0
- `rt-signal-group-20261014-03/native/component-1-verifier.log.gz`: processed 959 insns (limit 1000000) max_states_per_insn 5 total_states 71 peak_states 71 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 246 regular files and read 164 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-signal-group-20261014-03/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-group-20261014-03/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-group-20261014-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-group-20261014-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-group-20261014-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-group-20261014-03/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-group-20261014-03/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-group-20261014-03/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-signal-group-20261014-03.001.csv](rt-signal-group-20261014-03.001.csv), [rt-signal-group-20261014-03.002.csv](rt-signal-group-20261014-03.002.csv), [rt-signal-group-20261014-03.003.csv](rt-signal-group-20261014-03.003.csv).
