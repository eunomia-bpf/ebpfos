# u-caller-iterators-20261014

Recorded 2026-10-10 from `results/u-caller-iterators-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-20261014T025937Z-compiler-regressions.md](../../../docs/history/wk-runs/wk-20261014T025937Z-compiler-regressions.md):

> Raw U compiler evidence is under `results/u-caller-iterators-20261014/compiler-regressions/` and `compiler-regressions.json.gz`; WK's saved-output observer, checks and eleven-row readback are `results/wk-20261014T025937Z/u-compiler-recovery-readback{.py,-controls.json,.json}.gz`. It issues zero new compiler or KVM calls. Its first projection requests a nonexistent `busybox_source_functions_blocked` field and stops before writing an extract; the retained `u-compiler-recovery-readback-initial.json.gz` records that refusal. Reading the actual `busybox_source_roots` column fixes only the projection and preserves the source reach counts.

Recorded command/input/tool observations:

- `u-caller-iterators-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: elf: skipping unrecognized data section(23) .eh_frame
- `u-caller-iterators-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: elf: skipping relo section(24) .rel.eh_frame for section(23) .eh_frame
- `u-caller-iterators-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL

Observed results (source statements, including failed attempts):

- `u-caller-iterators-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-caller-iterators-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-caller-iterators-20261014/stats-2-trace_probe_match_command_args-before.load.log.gz`: libbpf: failed to load object '/trace_probe_match_command_args-before.o'
- `u-caller-iterators-20261014/allocators-0-pcpu_chunk_refresh_hint-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-caller-iterators-20261014/allocators-0-pcpu_chunk_refresh_hint-before.load.log.gz`: libbpf: failed to load object '/pcpu_chunk_refresh_hint-before.o'
- `u-caller-iterators-20261014/initial-exit-failure/objects.json.gz`: [14].arms.after.error=['opt-18', '-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T221458Z/induction.so']

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 565 regular files and read 127 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-caller-iterators-20261014.001.csv](u-caller-iterators-20261014.001.csv).
