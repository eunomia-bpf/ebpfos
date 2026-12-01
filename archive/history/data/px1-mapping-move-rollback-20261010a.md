# px1-mapping-move-rollback-20261010a

Recorded 2026-10-10 from `results/px1-mapping-move-rollback-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/mapping-move-rollback/README.md](../../../experiments/proto/archive/process-versions/mapping-move-rollback/README.md):

> Analysis, 32-row CSV,
> lesson.
> Raw: `results/px1-mapping-move-rollback-20261010a/`,
> retained compressed and untracked. Existing image read in place; temporary
> builds removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-mapping-move-rollback-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-move-rollback-20261010a/console.log.gz`: PX1_ROW index=0 layout=1 task_view=2 prefault=0 occupied=0 direction=0 dontunmap=0 mmap_ns=5270 victim_map_ns=0 prefault_ns=0 prefault_bad=0 reader_close_ns=2370 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=0 initial_fault_view=0 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 victim_before_readers=0 victim_before_vmas=0 victim_before_opens=0 victim_before_closes=0 victim_before_faults=0 victim_before_fault_view=0 victim_before_stores=0 victim_before_last_close_pgoff=0 victim_before_last_close_pages=0 move_failed=1 move_errno=5 move_ns=7530 restored_readers=1 restored_vmas=1
- `px1-mapping-move-rollback-20261010a/console.log.gz`: PX1_ROW index=1 layout=1 task_view=2 prefault=0 occupied=0 direction=0 dontunmap=1 mmap_ns=5400 victim_map_ns=0 prefault_ns=0 prefault_bad=0 reader_close_ns=1500 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=0 initial_fault_view=0 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 victim_before_readers=0 victim_before_vmas=0 victim_before_opens=0 victim_before_closes=0 victim_before_faults=0 victim_before_fault_view=0 victim_before_stores=0 victim_before_last_close_pgoff=0 victim_before_last_close_pages=0 move_failed=1 move_errno=5 move_ns=5280 restored_readers=1 restored_vmas=1
- `px1-mapping-move-rollback-20261010a/console.log.gz`: [    2.114889] kwatchdog (68) used greatest stack depth: 15568 bytes left
- `px1-mapping-move-rollback-20261010a/console.log.gz`: [    2.261886] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-mapping-move-rollback-20261010a/console.log.gz`: [    2.275534] busybox (70) used greatest stack depth: 13848 bytes left
- `px1-mapping-move-rollback-20261010a/summary.txt.gz`: PX1_EXIT=0
- `px1-mapping-move-rollback-20261010a:artifact-counts`: regular_files=6
- `px1-mapping-move-rollback-20261010a:artifact-counts`: member_bytes=16038

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-move-rollback-20261010a.001.csv](px1-mapping-move-rollback-20261010a.001.csv).
