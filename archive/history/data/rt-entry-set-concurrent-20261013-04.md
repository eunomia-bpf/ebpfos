# rt-entry-set-concurrent-20261013-04

Recorded 2026-10-10 from `results/rt-entry-set-concurrent-20261013-04`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt entry set concurrent 20261013 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-entry-set-concurrent-20261013-04/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)
- `rt-entry-set-concurrent-20261013-04/entry2-ir.log.gz`: !125 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-entry-set-concurrent-20261013-04/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-entry-set-concurrent-20261013-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-entry-set-concurrent-20261013-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-entry-set-concurrent-20261013-04/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-entry-set-concurrent-20261013-04/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/resul
- `rt-entry-set-concurrent-20261013-04/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/resul
- `rt-entry-set-concurrent-20261013-04/native/entry-0-0-loaded-3.log.gz`: processed 1057 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-entry-set-concurrent-20261013-04/native/entry-7-0-loaded-23.log.gz`: processed 1055 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-entry-set-concurrent-20261013-04/native/entry-2-1-rejected.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 340 regular files and read 147 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-entry-set-concurrent-20261013-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-concurrent-20261013-04/native/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-concurrent-20261013-04/native/sets.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-concurrent-20261013-04/native/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-concurrent-20261013-04/native/concurrent.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-concurrent-20261013-04/native/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-concurrent-20261013-04/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-concurrent-20261013-04/native/arrivals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-entry-set-concurrent-20261013-04.001.csv](rt-entry-set-concurrent-20261013-04.001.csv).
