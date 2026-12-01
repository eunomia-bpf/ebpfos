# rt-slot-tokens-20261013-01

Recorded 2026-10-10 from `results/rt-slot-tokens-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/slot-tokens-analysis.md](../../archive/experiments/rt-component-runtime/slot-tokens-analysis.md):

> Successful pair: `results/rt-slot-tokens-20261013-01/`. Both controller and BusyBox
> workload exits are zero. Eight pairs of actual held source calls receive distinct
> positive tickets. All sixteen crossed completions return `-ESTALE`; complete
> slot bytes remain unchanged and neither source syscall returns prematurely.
> The existing joint-drain test finishes callers individually and still refuses
> migration, publication and retirement until the second actual call finishes.

Recorded command/input/tool observations:

- `rt-slot-tokens-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)
- `rt-slot-tokens-20261013-01/entry2-ir.log.gz`: !125 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-slot-tokens-20261013-01/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-slot-tokens-20261013-01/orchestration.log.gz`: {'loaded_entries': '26', 'closed_entries': '26', 'rejected_second_entries': '8', 'publications': '9', 'source_calls': '336', 'outer_calls': '168', 'refusals': '88', 'reused_failed_entry_fds': '8', 'failures': '0'}
- `rt-slot-tokens-20261013-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-slot-tokens-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-slot-tokens-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-slot-tokens-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-slot-tokens-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/r
- `rt-slot-tokens-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-slot-tokens-20261013-01/work/compiler/r
- `rt-slot-tokens-20261013-01/native/entry-0-0-loaded-3.log.gz`: processed 1057 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-slot-tokens-20261013-01/native/entry-7-0-loaded-23.log.gz`: processed 1055 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-slot-tokens-20261013-01/native/entry-2-1-rejected.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 295 regular files and read 218 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-slot-tokens-20261013-01/compiled/offers.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-slot-tokens-20261013-01/compiled/claim-states.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-slot-tokens-20261013-01/compiled/slot-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-slot-tokens-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-slot-tokens-20261013-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-slot-tokens-20261013-01/compiled/sets.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-slot-tokens-20261013-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-slot-tokens-20261013-01/compiled/concurrent.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

51 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-slot-tokens-20261013-01.001.csv](rt-slot-tokens-20261013-01.001.csv), [rt-slot-tokens-20261013-01.002.csv](rt-slot-tokens-20261013-01.002.csv).
