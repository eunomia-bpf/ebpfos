# px1-pipe-reader-exec-failure-20261010a

Recorded 2026-10-10 from `results/px1-pipe-reader-exec-failure-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/pipe-reader-exec-failure/README.md](../../../experiments/proto/archive/process-versions/pipe-reader-exec-failure/README.md):

> Analysis, 24-row CSV,
> lesson.
> Raw: `results/px1-pipe-reader-exec-failure-20261010a/`,
> retained compressed and untracked. Existing image read in place; temporary
> builds removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-pipe-reader-exec-failure-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-reader-exec-failure-20261010a/console.log.gz`: PX1_ROW index=0 object_view=1 format_failure=0 cloexec=0 reader_task_view=2 reader_tid=73 done_tid=73 exec_tid=72 initial_fd_flags=0 initial_entries=1 initial_waiters=1 initial_registered=1 initial_active=1 exec_rc=-1 exec_errno=2 exec_ns=12460 trigger_to_failure_report_ns=68790 failed_fd_flags=0 failed_fd_view=1 retained_entries=1 retained_interrupts=0 retained_readers=1 retained_waiters=1 retained_registered=1 retained_active=1 quiet_ns=30174720 still_entries=1 still_waiters=1 still_registered=1 still_active=1 bytes_read=32 payload_bad=0 read_fd_view=1 write_to_read_ns=104320 read_ns=30557210 joined_fd_flags=0 joined_fd_view=1 aft
- `px1-pipe-reader-exec-failure-20261010a/console.log.gz`: PX1_ROW index=1 object_view=1 format_failure=0 cloexec=0 reader_task_view=2 reader_tid=75 done_tid=75 exec_tid=74 initial_fd_flags=0 initial_entries=1 initial_waiters=1 initial_registered=1 initial_active=1 exec_rc=-1 exec_errno=2 exec_ns=14580 trigger_to_failure_report_ns=73400 failed_fd_flags=0 failed_fd_view=1 retained_entries=1 retained_interrupts=0 retained_readers=1 retained_waiters=1 retained_registered=1 retained_active=1 quiet_ns=30155030 still_entries=1 still_waiters=1 still_registered=1 still_active=1 bytes_read=32 payload_bad=0 read_fd_view=1 write_to_read_ns=103180 read_ns=30612090 joined_fd_flags=0 joined_fd_view=1 aft
- `px1-pipe-reader-exec-failure-20261010a/console.log.gz`: [    1.197308] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-pipe-reader-exec-failure-20261010a/console.log.gz`: [    1.202581] busybox (66) used greatest stack depth: 13848 bytes left
- `px1-pipe-reader-exec-failure-20261010a/console.log.gz`: [    1.254820] px1-b (72) used greatest stack depth: 13688 bytes left
- `px1-pipe-reader-exec-failure-20261010a/summary.txt.gz`: PX1_EXIT=0
- `px1-pipe-reader-exec-failure-20261010a:artifact-counts`: regular_files=6
- `px1-pipe-reader-exec-failure-20261010a:artifact-counts`: member_bytes=14466

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-pipe-reader-exec-failure-20261010a.001.csv](px1-pipe-reader-exec-failure-20261010a.001.csv).
