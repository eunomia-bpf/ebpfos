# u-nested-source-loops-20261014

Recorded 2026-10-10 from `results/u-nested-source-loops-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/nested-source-loops-20261014/analysis.md](../../archive/experiments/u-imports/nested-source-loops-20261014/analysis.md):

> `rb_next`, `rb_prev`, `m_next` and `perf_event_groups_next` now admit with their
> real compiled callees. Both arms retain every preceding complete admission in
> this comparison. The generic rule preserves complete inner traversals and
> source effects; a representative nested scan matches separate native Linux
> on all 2,048 executions. WK acceptance and BusyBox-path counts remain pending.
>
> Raw: `results/u-nested-source-loops-20261014/`. The 2,347-row extract
> contains all 152 completed paired group loads, changes, host controls and every
> native comparison. Original kernel entries are loaded only, never executed.
>
> ## Generic compiler rule

Recorded command/input/tool observations:

- `u-nested-source-loops-20261014/stats-6-trace_probe_match_command_args-before.load.log.gz`: libbpf: elf: skipping unrecognized data section(24) .eh_frame
- `u-nested-source-loops-20261014/stats-6-trace_probe_match_command_args-before.load.log.gz`: libbpf: elf: skipping relo section(25) .rel.eh_frame for section(24) .eh_frame
- `u-nested-source-loops-20261014/stats-6-trace_probe_match_command_args-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL

Observed results (source statements, including failed attempts):

- `u-nested-source-loops-20261014/stats-1-data_push_tail-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -ENOENT
- `u-nested-source-loops-20261014/stats-1-data_push_tail-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -ENOENT
- `u-nested-source-loops-20261014/stats-1-data_push_tail-before.load.log.gz`: libbpf: failed to load object '/data_push_tail-before.o'
- `u-nested-source-loops-20261014/initial-image-change/objects.json.gz`: [74].arms.after.error=['opt-18', '-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T221458Z/types.so']
- `u-nested-source-loops-20261014/initial-image-change/objects.json.gz`: [75].arms.before.error=['opt-18', '-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T221458Z/types.so']
- `u-nested-source-loops-20261014/initial-image-change/objects.json.gz`: [75].arms.after.error=['opt-18', '-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T221458Z/types.so']

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,685 regular files and read 388 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-nested-source-loops-20261014.001.csv](u-nested-source-loops-20261014.001.csv).
