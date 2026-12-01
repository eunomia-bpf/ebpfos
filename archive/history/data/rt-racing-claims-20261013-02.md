# rt-racing-claims-20261013-02

Recorded 2026-10-10 from `results/rt-racing-claims-20261013-02`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/racing-claims-analysis.md](../../archive/experiments/rt-component-runtime/racing-claims-analysis.md):

> ## Execution and differential comparison
>
> Raw pair: `results/rt-racing-claims-20261013-02/`. Both controller and BusyBox
> workload exits are zero in each guest.
>
> | Observation per guest | Count |
> |---|---:|
> | Concurrent claim pairs / winners / busy refusals | 8 / 8 / 8 |
> | Producer pairs / initially deferred offers | 8 / 16 |
> | Accepted / completed inputs / original Linux calls | 168 / 168 / 336 |
> | Source loads / closes / rejected second entries | 26 / 26 / 8 |
> | Publications / two-source drains / remaining-call refusals | 9 / 8 / 24 |
> | Complete holder / input / object observations | 32 / 784 / 58 |
> | Copy cancellations / inverse refusals / partial journal reversals | 8 / 4 / 8 |
> | Residual registration targets / unexpected failures | 0 / 0 |

Recorded command/input/tool observations:

- `rt-racing-claims-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)
- `rt-racing-claims-20261013-02/entry2-ir.log.gz`: !125 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-racing-claims-20261013-02/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-racing-claims-20261013-02/orchestration.log.gz`: {'loaded_entries': '26', 'closed_entries': '26', 'rejected_second_entries': '8', 'publications': '9', 'source_calls': '336', 'outer_calls': '168', 'refusals': '88', 'reused_failed_entry_fds': '8', 'failures': '0'}
- `rt-racing-claims-20261013-02/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-racing-claims-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-racing-claims-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-racing-claims-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-racing-claims-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/wor
- `rt-racing-claims-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-claims-20261013-02/wor
- `rt-racing-claims-20261013-02/native/entry-0-0-loaded-3.log.gz`: processed 1057 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-racing-claims-20261013-02/native/entry-7-0-loaded-23.log.gz`: processed 1055 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-racing-claims-20261013-02/native/entry-2-1-rejected.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 292 regular files and read 215 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-racing-claims-20261013-02/compiled/offers.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-claims-20261013-02/compiled/claim-states.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-claims-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-claims-20261013-02/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-claims-20261013-02/compiled/sets.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-claims-20261013-02/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-claims-20261013-02/compiled/concurrent.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-claims-20261013-02/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

47 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-racing-claims-20261013-02.001.csv](rt-racing-claims-20261013-02.001.csv), [rt-racing-claims-20261013-02.002.csv](rt-racing-claims-20261013-02.002.csv).
