# rt-signal-layout-20261014-02

Recorded 2026-10-10 from `results/rt-signal-layout-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/signal-layout-analysis.md](../../archive/experiments/rt-component-runtime/signal-layout-analysis.md):

> - `results/rt-signal-layout-probe-20261014-01/`: retained header/schema and old
>   generator inventory with empty void/RCU domains; later selected-manager BTF
>   inspection. Host diagnostics only.
> - `results/rt-signal-layout-20261014-01/`: initial host default-policy control
>   refusal. No guest.
> - `results/rt-signal-layout-20261014-02/`: passing native guest and real compiled
>   stack rejection, with no compiled component requests. The executed control
>   header adds the three reference controls after the initial flat snapshot;
>   its actual source snapshot is retained separately.
> - `results/rt-signal-layout-20261014-03/`: final two KVM guests, 35-check extract,
>   exact plan comparison and preceding default-output controls. The final large
>   host control was added after the initial flat snapshot and retains a separate
>   tested source snapshot and command/output.
> - `results/rt-signal-layout-regression-20261014-01/`: fresh separate code-only
>   guests with preceding histories and executable sections unchanged.

Recorded command/input/tool observations:

- `rt-signal-layout-20261014-02/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !743, globals: !1631, splitDebugInlining: false, nameTableKind: None)
- `rt-signal-layout-20261014-02/component2-ir.log.gz`: !1647 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1648, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-signal-layout-20261014-02/component2-ir.log.gz`: !1649 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1650, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-signal-layout-20261014-02/component2-ir.log.gz`: !1913 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !1914}
- `rt-signal-layout-20261014-02/component2-ir.log.gz`: !2675 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !2676}
- `rt-signal-layout-20261014-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-signal-layout-20261014-02/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-layout-20261014-02/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-layout-20261014-02/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-layout-20261014-02/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-signal-layout-20261014-02/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-signal-layout-20261014-02/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-signal-layout-20261014-02/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-signal-layout-20261014-02/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-signal-layout-20261014-02/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-signal-layout-20261014-02/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-signal-layout-20261014-02/native/component-8-verifier.log.gz`: processed 971 insns (limit 1000000) max_states_per_insn 5 total_states 71 peak_states 71 mark_read 0
- `rt-signal-layout-20261014-02/native/component-5-verifier.log.gz`: processed 959 insns (limit 1000000) max_states_per_insn 5 total_states 71 peak_states 71 mark_read 0
- `rt-signal-layout-20261014-02/native/component-1-verifier.log.gz`: processed 959 insns (limit 1000000) max_states_per_insn 5 total_states 71 peak_states 71 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 266 regular files and read 171 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-signal-layout-20261014-02/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-layout-20261014-02/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-layout-20261014-02/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-layout-20261014-02/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-layout-20261014-02/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-layout-20261014-02/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-layout-20261014-02/native/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-signal-layout-20261014-02/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-signal-layout-20261014-02.001.csv](rt-signal-layout-20261014-02.001.csv), [rt-signal-layout-20261014-02.002.csv](rt-signal-layout-20261014-02.002.csv).
