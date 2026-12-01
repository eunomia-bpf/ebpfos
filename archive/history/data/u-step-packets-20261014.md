# u-step-packets-20261014

Recorded 2026-10-10 from `results/u-step-packets-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u step packets 20261014. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `u-step-packets-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: elf: skipping unrecognized data section(23) .eh_frame
- `u-step-packets-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: elf: skipping relo section(24) .rel.eh_frame for section(23) .eh_frame
- `u-step-packets-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -E2BIG

Observed results (source statements, including failed attempts):

- `u-step-packets-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -E2BIG
- `u-step-packets-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -E2BIG
- `u-step-packets-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: failed to load object '/trace_probe_match_command_args-before.o'
- `u-step-packets-20261014/mixed-header-fixture/fixture-before-verifier.log.gz`: BPF program is too large. Processed 1000001 insn
- `u-step-packets-20261014/mixed-header-fixture/fixture-before-verifier.log.gz`: stack depth 0+0+48+0
- `u-step-packets-20261014/mixed-header-fixture/fixture-before-verifier.log.gz`: processed 1000001 insns (limit 1000000) max_states_per_insn 4 total_states 9265 peak_states 9265 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 772 regular files and read 334 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-step-packets-20261014.001.csv](u-step-packets-20261014.001.csv).
