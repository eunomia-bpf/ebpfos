# rt-loadavg-group-20261014-04

Recorded 2026-10-10 from `results/rt-loadavg-group-20261014-04`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/loadavg-group-analysis.md](../../archive/experiments/rt-component-runtime/loadavg-group-analysis.md):

> - `results/rt-loadavg-selection-20261014-01/`: two-body selection, exact alias
>   binding, original and incorrectly pruned inputs, header probes and commands.
> - `results/rt-loadavg-group-20261014-01/`: retired input failure, no guest.
> - `results/rt-loadavg-group-20261014-02/`: native alias failure, no guest.
> - `results/rt-loadavg-group-20261014-03/`: two completed but semantically wrong
>   guests and the independent initializer rejection.
> - `results/rt-loadavg-group-20261014-04/`: two corrected guests, complete-input
>   global declaration audit and intermediate host negative control.
> - `results/rt-loadavg-group-20261014-05/`: final two guests, 26-check extract,
>   missing-state control, actual tools/objects and source snapshot.
> - `results/rt-loadavg-vma-regression-20261014-01/`: separate regression pair,
>   executed runner and later default-provider update snapshot.

Recorded command/input/tool observations:

- `rt-loadavg-group-20261014-04/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !179, globals: !527, splitDebugInlining: false, nameTableKind: None)
- `rt-loadavg-group-20261014-04/component2-ir.log.gz`: !548 = distinct !DICompileUnit(language: DW_LANG_C11, file: !549, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-loadavg-group-20261014-04/component2-ir.log.gz`: !557 = distinct !DICompileUnit(language: DW_LANG_C11, file: !558, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-loadavg-group-20261014-04/component2-ir.log.gz`: !835 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !836}
- `rt-loadavg-group-20261014-04/component2-ir.log.gz`: !1597 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1598}
- `rt-loadavg-group-20261014-04/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-04/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-04/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-04/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-04/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-04/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-loadavg-group-20261014-04/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-04/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-loadavg-group-20261014-04/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-loadavg-group-20261014-04/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-loadavg-group-20261014-04/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-loadavg-group-20261014-04/native/component-8-verifier.log.gz`: processed 750 insns (limit 1000000) max_states_per_insn 5 total_states 57 peak_states 66 mark_read 0
- `rt-loadavg-group-20261014-04/native/component-5-verifier.log.gz`: processed 778 insns (limit 1000000) max_states_per_insn 5 total_states 57 peak_states 66 mark_read 0
- `rt-loadavg-group-20261014-04/native/component-1-verifier.log.gz`: processed 778 insns (limit 1000000) max_states_per_insn 5 total_states 57 peak_states 66 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 240 regular files and read 162 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-loadavg-group-20261014-04/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-group-20261014-04/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-group-20261014-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-group-20261014-04/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-group-20261014-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-group-20261014-04/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-group-20261014-04/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-group-20261014-04/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-loadavg-group-20261014-04.001.csv](rt-loadavg-group-20261014-04.001.csv), [rt-loadavg-group-20261014-04.002.csv](rt-loadavg-group-20261014-04.002.csv).
