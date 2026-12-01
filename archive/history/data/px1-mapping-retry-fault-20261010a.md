# px1-mapping-retry-fault-20261010a

Recorded 2026-10-10 from `results/px1-mapping-retry-fault-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 mapping retry fault 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-mapping-retry-fault-20261010a/console.log.gz`: Booting from ROM...
[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-retry-fault-20261010a/console.log.gz`: PX1_ROW index=0 layout=1 task_view=2 drop=0 page=0 wait_ms=10 repeat=0 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=0 initial_fault_view=0 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 read_failed=0 read_errno=0 read_value=287484603 read_ns=10165230 unmap_rc=0 unmap_ioctl_ns=10256130 unmap_body_ns=10247630 wake_delay_ns=10033910 fault_wait_ns=10138020 fault_flags=2580 gated=1 gate_page=0 fault_completed=1 close_completed=1 timer_readers=1 timer_vmas=1 timer_closes=0 timer_completed=0 pins=0 timer_pins=0 timer_[    1.875135] input: ImExPS/2 Generic Explorer Mouse as /device
- `px1-mapping-retry-fault-20261010a/console.log.gz`: file_refs=1 timer_unmap_done=0 resume_readers=1 resume_vmas=1 resume_closes=0 resume_file_refs=1 resume_view=1 resume_magic=287484603 resume_valid=1 fault_result=0 fault_begin_ns=1461579690 unlock_ns=0 unmap_begin_ns=1461616020 delay_origin_ns=1461616130 wake_ns=1471650040 fault_end_ns=1471717710 close_ns=1471860390 unmap_end_ns=1471863650 reader_release_ns=1471864750 mincore_failed=1 mincore_errno=12 final_readers=0 final_vmas=0 final_opens=1 final_closes=1 final_faults=1 final_fault_view=1 final_stores=0 final_last_close_pgoff=0 final_last_close_pages=3 release_vmas=0 release_closes=1 read_done=1 unmap_done=1 first_page_faults=1 s
- `px1-mapping-retry-fault-20261010a/console.log.gz`: [    1.769597] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-mapping-retry-fault-20261010a/console.log.gz`: [    1.784818] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-mapping-retry-fault-20261010a/console.log.gz`: [    1.814280] busybox (70) used greatest stack depth: 13808 bytes left
- `px1-mapping-retry-fault-20261010a/summary.txt.gz`: PX1_CLIENT cases=32 status=pass
- `px1-mapping-retry-fault-20261010a/summary.txt.gz`: [    3.807821] PX1_RESULT created=32 freed=32 live=0 wrong_layout=0 reader_releases=32 dirty_releases=0 mappings_opened=32 mappings_closed=32 map_faults=32 map_stores=0 pages_allocated=96 pages_freed=96 gated_faults=32 timer_wakes=32 read_calls=32 read_errors=16 unmap_calls=32 closes_during_fault=16 pin_gets=16 pin_puts=16 retry_returns=16
- `px1-mapping-retry-fault-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The committed [experiment analysis](../../../experiments/proto/archive/process-versions/mapping-retry-fault/analysis.md) and [paired measurements](../../../experiments/proto/archive/process-versions/mapping-retry-fault/measurements.csv) distinguish the native lock-retaining control from a retry fault that pins its original file before dropping the mapping lock. In the retry cases the VMA closes while the callback is still sleeping; its original file remains valid until the callback releases the pin, and the resumed native read reports EFAULT. This measures native Linux lifetime behavior; it is not BPF admission or component replacement.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-retry-fault-20261010a.001.csv](px1-mapping-retry-fault-20261010a.001.csv).
