# rt-load-sched-regression-20261014-01

Recorded 2026-10-10 from `results/rt-load-sched-regression-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/load-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/load-analysis.md):

> Run02 executes the six-entry group without the scalar oracle. Run03 adds the
> native observer/replay and supplies the final77 checks; selected Linux source
> is byte-identical between them. `results/rt-load-sched-regression-20261014-01/`
> freshly repeats the preceding five-entry group on the final harness and passes
> 68 checks, with source and both field tables unchanged. Saved119 filesystem
> lifecycle/130 rseq checks are re-extracted, not re-executed.

Recorded command/input/tool observations:

- `rt-load-sched-regression-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !344, globals: !813, splitDebugInlining: false, nameTableKind: None)
- `rt-load-sched-regression-20261014-01/component2-ir.log.gz`: !852 = distinct !DICompileUnit(language: DW_LANG_C11, file: !853, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !854, retainedTypes: !1407, globals: !5847, splitDebugInlining: false, nameTableKind: None)
- `rt-load-sched-regression-20261014-01/component2-ir.log.gz`: !5852 = distinct !DICompileUnit(language: DW_LANG_C11, file: !5853, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !5854, retainedTypes: !6706, globals: !401, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-load-sched-regression-20261014-01/component2-ir.log.gz`: !1354 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-load-sched-regression-20261014-01/component2-ir.log.gz`: !1355 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-load-sched-regression-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/runtime-compiler/identities.so", "-
- `rt-load-sched-regression-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-load-sched-regression-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-load-sched-regression-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-load-sched-regression-20261014-01/compiled/control-missing-field-authority-avg_vruntime.log.gz`: processed 103 insns (limit 1000000) max_states_per_insn 0 total_states 6 peak_states 6 mark_read 0
- `rt-load-sched-regression-20261014-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-load-sched-regression-20261014-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 172 regular files and read 120 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-load-sched-regression-20261014-01/compiled/final-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-load-sched-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-load-sched-regression-20261014-01/compiled/counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-load-sched-regression-20261014-01/compiled/exec-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-load-sched-regression-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-load-sched-regression-20261014-01/compiled/operations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-load-sched-regression-20261014-01/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-load-sched-regression-20261014-01/compiled/call-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

22 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-load-sched-regression-20261014-01.001.csv](rt-load-sched-regression-20261014-01.001.csv).
