# px1-mapping-copy-surviving-prefix-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-surviving-prefix-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 mapping copy surviving prefix 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-mapping-copy-surviving-prefix-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-surviving-prefix-20261010a/summary.txt`: PX1_ROW index=0 partial=0 old_view=1 task_view=2 nozero=0 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=1 old_magic=1359020033 old_byte=33 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_readers=1 old_held_vmas=0 old_held_opens=1 old_held_closes=1 o
- `px1-mapping-copy-surviving-prefix-20261010a/summary.txt`: PX1_ROW index=1 partial=0 old_view=1 task_view=2 nozero=0 prefix=32 length=96 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=2 old_magic=1359020034 old_byte=34 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_readers=1 old_held_vmas=0 old_held_opens=1 old_held_closes=1
- `px1-mapping-copy-surviving-prefix-20261010a/summary.txt`: PX1_ROW index=2 partial=0 old_view=1 task_view=2 nozero=1 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=3 old_magic=1359020035 old_byte=35 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_readers=1 old_held_vmas=0 old_held_opens=1 old_held_closes=1 o
- `px1-mapping-copy-surviving-prefix-20261010a/console.log.gz`: PX1_CLIENT cases=64 status=pass
- `px1-mapping-copy-surviving-prefix-20261010a/console.log.gz`: [   36.693864] px1-b (77) used greatest stack depth: 13280 bytes left
- `px1-mapping-copy-surviving-prefix-20261010a/console.log.gz`: [   36.848173] PX1_RESULT created=64 freed=64 live=0 wrong_layout=0 reader_releases=64 dirty_releases=0 mappings_opened=128 mappings_closed=128 map_faults=128 map_stores=0 pages_allocated=192 pages_freed=192 gated_faults=64 timer_wakes=64 copy_calls=64 short_copies=64 unmap_calls=64 closes_during_fault=64 pin_gets=64 pin_puts=64 retry_returns=64

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The native guest control compares a fully removed user mapping with a mapping whose original prefix survives while a gated fault interrupts copying. The [CSV](px1-mapping-copy-surviving-prefix-20261010a.001.csv) and following pages retain per-case prefix and residual-copy observations, mapping callbacks, reader pins and final resource release. The saved client reports passing cases and the module reports balanced release. This remains bounded native evidence about user-copy and mapping lifetimes; it supplies no compiled eBPF execution or proof for arbitrary concurrent mappings.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-surviving-prefix-20261010a.001.csv](px1-mapping-copy-surviving-prefix-20261010a.001.csv), [px1-mapping-copy-surviving-prefix-20261010a.002.csv](px1-mapping-copy-surviving-prefix-20261010a.002.csv), [px1-mapping-copy-surviving-prefix-20261010a.003.csv](px1-mapping-copy-surviving-prefix-20261010a.003.csv).
