# px1-mapping-copy-second-rebind-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-second-rebind-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

This native KVM follow-up replaces the prefix-page mapping with a new reader/layout while the second entered recovery fault sleeps with the original reader-file pin. Cold and prefaulted replacements are compared across unaligned destination offsets and both copy APIs. The saved fields show the original callback owner surviving both unmaps and native recovery subsequently reading the replacement prefix page; reported progress and destination bytes therefore need separate interpretation. The CSV preserves source-owner, replacement-page, fault, byte and timing observations, and the guest reports passing outcomes and balanced final allocation totals. Timings include deliberately scheduled waits. This does not execute BPF, replace machine code or establish general retirement safety. One serial case contains interrupted fields in the generic extract; raw remains held for the completed experiment extraction before retirement.

Recorded command/input/tool observations:

- `px1-mapping-copy-second-rebind-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-second-rebind-20261010a/console.log.gz`: eld0_last_close_pages=1 held0_completed=1 held0_pins=1 held0_copy_done=0 held0_unmap_done=1 held0_reader_release_ns=0 held1_readers=1 held1_vmas=0 held1_opens=3 held1_closes=3 held1_faults=3 held1_fault_view=1 held1_stores=0 held1_last_close_pgoff=2 held1_last_close_pages=1 held1_completed=2 held1_pins=1 held1_copy_done=0 held1_unmap_done=2 held1_reader_release_ns=0 done_readers=0 done_vmas=0 done_opens=3 done_closes=3 done_faults=3 done_fault_view=1 done_stores=0 done_last_close_pgoff=2 done_last_close_pages=1 done_completed=3 done_pins=0 done_copy_done=1 done_unmap_done=2 done_reader_release_ns=1076294809 final_readers=0 final_vma
- `px1-mapping-copy-second-rebind-20261010a/console.log.gz`: PX1_ROW index=1 warm=0 remove_all=1 offset=1 nozero=0 prefix=32 length=96 wait_ms=10 old_view=1 task_view=2 old_id=3 old_magic=1359020035 old_byte=35 erms=0 fsrm=0 destination_mod8=1 mid_outside_bad=0 second_outside_bad=0 final_outside_bad=0 copy_rc=0 copy_errno=0 copy_left=64 reported_copied=32 copy_ns=20697020 mid_left=4294967295 second_left=4294967295 advice_begin_ns=1322168449 advice_end_ns=1322178459 advice_ns=10010 unmap0_ioctl_ns=29192950 unmap1_ioctl_ns=10187670 join_ns=10398710 cleanup_ns=19450 initial_flags=2644 initial_fault_ns=1292888439 last_flags=2580 last_fault_ns=1332294909 first_faults=2 second_faults=1 third_faults
- `px1-mapping-copy-second-rebind-20261010a/console.log.gz`: [    1.297452] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-mapping-copy-second-rebind-20261010a/console.log.gz`: [    1.302872] busybox (66) used greatest stack depth: 13840 bytes left
- `px1-mapping-copy-second-rebind-20261010a/console.log.gz`: [    1.430179] busybox (70) used greatest stack depth: 13488 bytes left
- `px1-mapping-copy-second-rebind-20261010a/summary.txt.gz`: PX1_CLIENT cases=56 status=pass
- `px1-mapping-copy-second-rebind-20261010a/summary.txt.gz`: [   15.240055] PX1_RESULT created=112 freed=112 live=0 wrong_layout=0 reader_releases=112 dirty_releases=0 mappings_opened=224 mappings_closed=224 map_faults=224 map_stores=0 pages_allocated=336 pages_freed=336 gated_faults=112 timer_wakes=112 copy_calls=56 short_copies=56 unmap_calls=112 closes_during_fault=168 pin_gets=112 pin_puts=112 retry_returns=112
- `px1-mapping-copy-second-rebind-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-second-rebind-20261010a.001.csv](px1-mapping-copy-second-rebind-20261010a.001.csv), [px1-mapping-copy-second-rebind-20261010a.002.csv](px1-mapping-copy-second-rebind-20261010a.002.csv), [px1-mapping-copy-second-rebind-20261010a.003.csv](px1-mapping-copy-second-rebind-20261010a.003.csv), [px1-mapping-copy-second-rebind-20261010a.004.csv](px1-mapping-copy-second-rebind-20261010a.004.csv), [px1-mapping-copy-second-rebind-20261010a.005.csv](px1-mapping-copy-second-rebind-20261010a.005.csv), [px1-mapping-copy-second-rebind-20261010a.006.csv](px1-mapping-copy-second-rebind-20261010a.006.csv).
