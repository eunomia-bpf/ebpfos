# rt-program-references-20261012-07.tar.gz

Recorded 2026-10-10 from `results/rt-program-references-20261012-07.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/loaded-effects-analysis.md](../../archive/experiments/rt-component-runtime/loaded-effects-analysis.md):

> Reference-only regression 07
> and bare-loader regression 10
> exercise the concrete load API and common fixture changes in separate KVM
> pairs. Regression CSV retains nine loads,
> eight publications and 272 source calls in reference mode, and eight loads,
> 128 calls and eight closes in bare mode, with zero failures in both guests.

Recorded command/input/tool observations:

- `rt-program-references-20261012-07/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !841, globals: !2142, splitDebugInlining: false, nameTableKind: None)
- `rt-program-references-20261012-07/entry2-ir.log.gz`: !2166 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-program-references-20261012-07/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !841, globals: !2142, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-program-references-20261012-07/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-program-references-20261012-07/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-program-references-20261012-07/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-program-references-20261012-07/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-program-references-20261012-07/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-program-references-20261012-07/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-prog
- `rt-program-references-20261012-07/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-07/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-prog
- `rt-program-references-20261012-07/native/child-5-verifier.log.gz`: processed 757 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0
- `rt-program-references-20261012-07/native/child-7-verifier.log.gz`: stack depth 24+0+0+0
- `rt-program-references-20261012-07/native/child-7-verifier.log.gz`: processed 757 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 160 regular files and read 108 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-program-references-20261012-07/compiled/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-references-20261012-07/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-references-20261012-07/compiled/inflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-references-20261012-07/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-references-20261012-07/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-references-20261012-07/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-references-20261012-07/compiled/manager-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-references-20261012-07/native/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

13 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-program-references-20261012-07.tar.gz.001.csv](rt-program-references-20261012-07.tar.gz.001.csv).
