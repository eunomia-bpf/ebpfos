# px1-mapping-sleeping-fault-20261010a

Recorded 2026-10-10 from `results/px1-mapping-sleeping-fault-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/mapping-sleeping-fault/README.md](../../../experiments/proto/archive/process-versions/mapping-sleeping-fault/README.md):

> Analysis, 32-row CSV,
> lesson.
> Raw: `results/px1-mapping-sleeping-fault-20261010a/`,
> retained compressed and untracked. Existing image read in place; temporary
> builds removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-mapping-sleeping-fault-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-sleeping-fault-20261010a/console.log.gz`: PX1_ROW index=0 layout=1 task_view=2 prefault=0 page=0 wait_ms=10 repeat=0 prefault_ns=0 prefault_bad=0 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=0 initial_fault_view=0 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 read_failed=0 read_errno=0 read_value=287484603 read_ns=10179080 unmap_rc=0 unmap_ioctl_ns=10323110 unmap_body_ns=10305990 wake_delay_ns=10054720 fault_wait_ns=10147230 fault_flags=2580 gated=1 gate_page=0 fault_completed=1 close_completed=1 timer_readers=1 timer_vmas=1 timer_closes=0 timer_completed=0 fault_begin_ns=938256320 unmap_begin_ns=938265450 wake_ns
- `px1-mapping-sleeping-fault-20261010a/console.log.gz`: PX1_ROW index=1 layout=1 task_view=2 prefault=0 page=0 wait_ms=10 repeat=1 prefault_ns=0 prefault_bad=0 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=0 initial_fault_view=0 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 read_failed=0 read_errno=0 read_value=287484603 read_ns=38058600 unmap_rc=0 unmap_ioctl_ns=10232030 unmap_body_ns=10222680 wake_delay_ns=10026060 fault_wait_ns=38027430 fault_flags=2580 gated=1 gate_page=0 fault_completed=1 close_completed=1 timer_readers=1 timer_vmas=1 timer_closes=0 timer_completed=0 fault_begin_ns=950909830 unmap_begin_ns=978864280 wake_ns
- `px1-mapping-sleeping-fault-20261010a/console.log.gz`: [    1.246801] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-mapping-sleeping-fault-20261010a/console.log.gz`: [    1.252019] busybox (66) used greatest stack depth: 13848 bytes left
- `px1-mapping-sleeping-fault-20261010a/console.log.gz`: Linux (none) 7.1.8-00269-gb809cfaaf37b-dirty #63[    1.256723] busybox (69) used greatest stack depth: 13840 bytes left
- `px1-mapping-sleeping-fault-20261010a/summary.txt.gz`: PX1_EXIT=0
- `px1-mapping-sleeping-fault-20261010a:artifact-counts`: regular_files=6
- `px1-mapping-sleeping-fault-20261010a:artifact-counts`: member_bytes=16444

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-sleeping-fault-20261010a.001.csv](px1-mapping-sleeping-fault-20261010a.001.csv).
