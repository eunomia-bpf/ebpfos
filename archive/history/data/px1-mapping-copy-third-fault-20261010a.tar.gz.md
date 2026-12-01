# px1-mapping-copy-third-fault-20261010a.tar.gz

Recorded 2026-10-10 from `results/px1-mapping-copy-third-fault-20261010a.tar.gz`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/process-versions/mapping-copy-third-fault/README.md](../../../experiments/proto/archive/process-versions/mapping-copy-third-fault/README.md):

> Analysis, 56-row CSV,
> lesson.
> Raw: `results/px1-mapping-copy-third-fault-20261010a/`,
> compressed, untracked and retained. Existing image read in place; temporary
> builds removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: pleted=0 c_verified_pins=0 c_verified_copy_done=0 c_verified_unmap_done=0 c_verified_reader_release_ns=0 c_final_readers=0 c_final_vmas=0 c_final_opens=0 c_final_closes=0 c_final_faults=0 c_final_fault_view=0 c_final_stores=0 c_final_last_close_pgoff=0 c_final_last_close_pages=0 c_final_completed=0 c_final_pins=0 c_final_copy_done=0 c_final_unmap_done=0 c_final_reader_release_ns=0 a_close_completed=2 a_close_ns=749701860 a_release_vmas=0 a_release_closes=3 b_close_completed=0 b_close_ns=759880610 b_release_vmas=0 b_release_closes=1 c_close_completed=0 c_close_ns=0 c_release_vmas=0 c_release_closes=0 discarded_failed=0 discarded_errn
- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: PX1_ROW index=1 rebind=0 offset=1 nozero=0 prefix=32 length=96 wait_ms=10 task_view=2 a_view=1 b_view=2 c_view=0 a_id=3 b_id=4 c_id=0 a_byte=35 b_byte=36 c_byte=0 a_magic=1359020035 b_magic=1359085572 c_magic=0 erms=0 fsrm=0 destination_mod8=1 copy_rc=0 copy_errno=0 copy_left=65 reported_copied=31 copy_ns=30794340 mid_left=4294967295 third_left=4294967295 outside_bad=0 advice_begin_ns=1002116620 advice_end_ns=1002127880 advice_ns=11260 map_b_begin_ns=1012402410 map_b_end_ns=1012406360 map_b_ns=3950 map_c_begin_ns=0 map_c_end_ns=0 map_c_ns=0 verify_begin_ns=0 verify_end_ns=0 source_bad=0 unmap0_ioctl_ns=205740 unmap1_ioctl_ns=1022238
- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: [    1.101945] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: [    1.107355] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-mapping-copy-third-fault-20261010a/console.log.gz`: [    1.128257] busybox (72) used greatest stack depth: 13800 bytes left
- `px1-mapping-copy-third-fault-20261010a/summary.txt.gz`: d_word_17=400863[   17.576736] PX1_RESULT created=140 freed=140 live=0 wrong_layout=0 reader_releases=140 dirty_releases=0 mappings_opened=252 mappings_closed=252 map_faults=252 map_stores=0 pages_allocated=420 pages_freed=420 gated_faults=168 timer_wakes=168 copy_calls=56 short_copies=56 unmap_calls=168 closes_during_fault=224 pin_gets=168 pin_puts=168 retry_returns=168
- `px1-mapping-copy-third-fault-20261010a/summary.txt.gz`: PX1_CLIENT cases=56 status=pass
- `px1-mapping-copy-third-fault-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-third-fault-20261010a.tar.gz.001.csv](px1-mapping-copy-third-fault-20261010a.tar.gz.001.csv), [px1-mapping-copy-third-fault-20261010a.tar.gz.002.csv](px1-mapping-copy-third-fault-20261010a.tar.gz.002.csv), [px1-mapping-copy-third-fault-20261010a.tar.gz.003.csv](px1-mapping-copy-third-fault-20261010a.tar.gz.003.csv), [px1-mapping-copy-third-fault-20261010a.tar.gz.004.csv](px1-mapping-copy-third-fault-20261010a.tar.gz.004.csv), [px1-mapping-copy-third-fault-20261010a.tar.gz.005.csv](px1-mapping-copy-third-fault-20261010a.tar.gz.005.csv), [px1-mapping-copy-third-fault-20261010a.tar.gz.006.csv](px1-mapping-copy-third-fault-20261010a.tar.gz.006.csv), [px1-mapping-copy-third-fault-20261010a.tar.gz.007.csv](px1-mapping-copy-third-fault-20261010a.tar.gz.007.csv).
