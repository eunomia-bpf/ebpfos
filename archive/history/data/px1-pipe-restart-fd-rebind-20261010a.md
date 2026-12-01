# px1-pipe-restart-fd-rebind-20261010a

Recorded 2026-10-10 from `results/px1-pipe-restart-fd-rebind-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/pipe-restart-fd-rebind/README.md](../../../experiments/proto/archive/process-versions/pipe-restart-fd-rebind/README.md):

> Analysis, 24-row CSV,
> lesson.
> Raw: `results/px1-pipe-restart-fd-rebind-20261010a/`,
> retained compressed and untracked. Existing image read in place; temporary
> builds removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-pipe-restart-fd-rebind-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-restart-fd-rebind-20261010a/console.log.gz`: [    1.265409] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-pipe-restart-fd-rebind-20261010a/console.log.gz`: [    1.277972] busybox (67) used greatest stack depth: 13848 bytes left
- `px1-pipe-restart-fd-rebind-20261010a/console.log.gz`: PX1_ROW index=23 old_view=2 rebind=1 replacement_view=1 reader_task_view=1 target_fd=4 source_fd=6 dup_rc=4 dup_error=0 dup_ns=2070 signal_to_ha[    2.982022] PX1_RESULT created=48 freed=48 live=0 wrong_layout=0 reads=72 writes=48 sleeping_reads=48 entries=96 interrupted_waits=24
- `px1-pipe-restart-fd-rebind-20261010a/summary.txt.gz`: PX1_EXIT=0
- `px1-pipe-restart-fd-rebind-20261010a:artifact-counts`: regular_files=6
- `px1-pipe-restart-fd-rebind-20261010a:artifact-counts`: member_bytes=13492

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-pipe-restart-fd-rebind-20261010a.001.csv](px1-pipe-restart-fd-rebind-20261010a.001.csv).
