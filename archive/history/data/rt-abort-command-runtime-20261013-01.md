# rt-abort-command-runtime-20261013-01

Recorded 2026-10-10 from `results/rt-abort-command-runtime-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/abort-command-analysis.md](../../archive/experiments/rt-component-runtime/abort-command-analysis.md):

> | KVM pair | Inputs / original calls per guest | Held abort cases per guest | Result |
> | --- | ---: | ---: | --- |
> | `rt-abort-command-unsafe-20261013-03` | 2 / 4 before the counterexample | 1 | Old token 51 aborts new token 53; expected diagnostic exit 12 |
> | `rt-abort-command-20261013-02` | 168 / 336 | 8 | Abort, publish and restart each refuse eight times; zero failures |
> | `rt-abort-command-runtime-20261013-01` | 160 / 320 | 8 | Same command refusals; actual manager replacement passes |

Recorded command/input/tool observations:

- `rt-abort-command-runtime-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)
- `rt-abort-command-runtime-20261013-01/entry2-ir.log.gz`: !125 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-abort-command-runtime-20261013-01/runtime-owner-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !842, globals: !2095, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-abort-command-runtime-20261013-01/orchestration.log.gz`: {'loaded_entries': '26', 'closed_entries': '26', 'rejected_second_entries': '8', 'publications': '9', 'source_calls': '320', 'outer_calls': '160', 'refusals': '88', 'reused_failed_entry_fds': '8', 'failures': '0'}
- `rt-abort-command-runtime-20261013-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-abort-command-runtime-20261013-01/manager2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/manager2-idioms.bc", "-o", "/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/manager2-assembly.bc"], "rc": 0}
- `rt-abort-command-runtime-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-abort-command-runtime-20261013-01/runtime-owner-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-abort-command-runtime-20261013-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-ab
- `rt-abort-command-runtime-20261013-01/native/entry-0-0-loaded-3.log.gz`: processed 1057 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-abort-command-runtime-20261013-01/native/entry-7-0-loaded-23.log.gz`: processed 1055 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-abort-command-runtime-20261013-01/native/entry-2-1-rejected.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 372 regular files and read 286 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-abort-command-runtime-20261013-01/compiled/completion-states.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-abort-command-runtime-20261013-01/compiled/runtime-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-abort-command-runtime-20261013-01/compiled/completion-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-abort-command-runtime-20261013-01/compiled/abort-commands.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-abort-command-runtime-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-abort-command-runtime-20261013-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-abort-command-runtime-20261013-01/compiled/sets.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-abort-command-runtime-20261013-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

70 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-abort-command-runtime-20261013-01.001.csv](rt-abort-command-runtime-20261013-01.001.csv), [rt-abort-command-runtime-20261013-01.002.csv](rt-abort-command-runtime-20261013-01.002.csv), [rt-abort-command-runtime-20261013-01.003.csv](rt-abort-command-runtime-20261013-01.003.csv), [rt-abort-command-runtime-20261013-01.004.csv](rt-abort-command-runtime-20261013-01.004.csv).
