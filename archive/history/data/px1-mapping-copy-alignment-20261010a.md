# px1-mapping-copy-alignment-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-alignment-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 mapping copy alignment 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-mapping-copy-alignment-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-alignment-20261010a/summary.txt`: PX1_ROW index=0 old_view=1 new_view=2 task_view=2 different=1 prefault=0 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=1 new_id=2 old_magic=1359020033 new_magic=1359085570 old_byte=33 new_byte=34 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_reade
- `px1-mapping-copy-alignment-20261010a/summary.txt`: PX1_ROW index=1 old_view=1 new_view=2 task_view=2 different=1 prefault=0 prefix=32 length=96 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=3 new_id=4 old_magic=1359020035 new_magic=1359085572 old_byte=35 new_byte=36 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_read
- `px1-mapping-copy-alignment-20261010a/summary.txt`: PX1_ROW index=2 old_view=1 new_view=2 task_view=2 different=1 prefault=1 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=5 new_id=6 old_magic=1359020037 new_magic=1359085574 old_byte=37 new_byte=38 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_reade
- `px1-mapping-copy-alignment-20261010a/console.log.gz`: PX1_ROW index=31 old_view=1 new_view=2 task_view=2 different=1 prefault=1 prefix=32 length=96 wait_ms=10 offset=7 destination_mod8=7 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=63 new_id=64 old_magic=1359020095 new_magic=1359085632 old_byte=95 new_byte=96 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_r
- `px1-mapping-copy-alignment-20261010a/console.log.gz`: PX1_CLIENT cases=32 status=pass
- `px1-mapping-copy-alignment-20261010a/console.log.gz`: [    6.079366] PX1_RESULT created=64 freed=64 live=0 wrong_layout=0 reader_releases=64 dirty_releases=0 mappings_opened=64 mappings_closed=64 map_faults=142 map_stores=0 pages_allocated=192 pages_freed=192 gated_faults=32 timer_wakes=32 copy_calls=32 short_copies=0 unmap_calls=32 closes_during_fault=32 pin_gets=32 pin_puts=32 retry_returns=32

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](px1-mapping-copy-alignment-20261010a.001.csv) records a native KVM mapping-retry copy control across destination alignments, copied-prefix lengths and prefault choices. Its per-case fields retain the old and new mapping identities, copied-byte observations and checks outside the copy range. The client reports success with no live objects in final accounting. The saved ERMS and FSRM fields constrain this CPU/image result; these observations establish no compiled eBPF behavior or result for every copy implementation.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-alignment-20261010a.001.csv](px1-mapping-copy-alignment-20261010a.001.csv), [px1-mapping-copy-alignment-20261010a.002.csv](px1-mapping-copy-alignment-20261010a.002.csv).
