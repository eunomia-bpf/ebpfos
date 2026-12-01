# rt-binprm-load-failure-regression-20261014-01

Recorded 2026-10-10 from `results/rt-binprm-load-failure-regression-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/binprm-load-failure-analysis.md](../../archive/experiments/rt-component-runtime/binprm-load-failure-analysis.md):

> | Raw root under `results/` | Scope |
> |---|---|
> | `rt-binprm-load-failure-20261014-01/` | Rejected exec replacement loads, separate native/eBPF guests |
> | `rt-binprm-load-failure-regression-20261014-01/` | Complete preceding exec-input test, separate native/eBPF guests |
> | `rt-binprm-load-failure-wheel-regression-20261014-01/` | Complete preceding wheel recovery test, separate native/eBPF guests |

Recorded command/input/tool observations:

- `rt-binprm-load-failure-regression-20261014-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !73, globals: !152, splitDebugInlining: false, nameTableKind: None)
- `rt-binprm-load-failure-regression-20261014-01/entry2-ir.log.gz`: !178 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-binprm-load-failure-regression-20261014-01/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-binprm-load-failure-regression-20261014-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-binprm-load-failure-regression-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/identities.so
- `rt-binprm-load-failure-regression-20261014-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-load-failure-regression-20261014-01/work/compiler/identities.so
- `rt-binprm-load-failure-regression-20261014-01/native/component-8-verifier.log.gz`: processed 1599 insns (limit 1000000) max_states_per_insn 4 total_states 86 peak_states 210 mark_read 0
- `rt-binprm-load-failure-regression-20261014-01/native/component-5-verifier.log.gz`: processed 1602 insns (limit 1000000) max_states_per_insn 4 total_states 85 peak_states 209 mark_read 0
- `rt-binprm-load-failure-regression-20261014-01/native/component-1-verifier.log.gz`: processed 1602 insns (limit 1000000) max_states_per_insn 4 total_states 85 peak_states 209 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 278 regular files and read 184 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-binprm-load-failure-regression-20261014-01/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-load-failure-regression-20261014-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-load-failure-regression-20261014-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-load-failure-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-load-failure-regression-20261014-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-load-failure-regression-20261014-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-load-failure-regression-20261014-01/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-load-failure-regression-20261014-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

28 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-binprm-load-failure-regression-20261014-01.001.csv](rt-binprm-load-failure-regression-20261014-01.001.csv).
