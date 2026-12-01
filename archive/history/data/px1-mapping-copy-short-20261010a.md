# px1-mapping-copy-short-20261010a

Recorded 2026-10-10 from `results/px1-mapping-copy-short-20261010a`. Run date 2026-10-10 (name); workstream PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 mapping copy short 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-mapping-copy-short-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-mapping-copy-short-20261010a/console.log.gz`: PX1_ROW index=0 old_view=1 task_view=2 nozero=0 prefix=8 length=72 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=1 old_magic=1359020033 old_byte=33 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_readers=1 old_held_vmas=0 old_held_opens=1 old_held_closes=1 old_held_fa
- `px1-mapping-copy-short-20261010a/console.log.gz`: PX1_ROW index=1 old_view=1 task_view=2 nozero=0 prefix=32 length=96 wait_ms=10 offset=0 destination_mod8=0 erms=0 fsrm=0 mid_outside_bad=0 final_outside_bad=0 old_id=2 old_magic=1359020034 old_byte=34 initial_readers=1 initial_vmas=1 initial_opens=1 initial_closes=0 initial_faults=1 initial_fault_view=1 initial_stores=0 initial_last_close_pgoff=0 initial_last_close_pages=0 unmapped_readers=1 unmapped_vmas=0 unmapped_opens=1 unmapped_closes=1 unmapped_faults=2 unmapped_fault_view=1 unmapped_stores=0 unmapped_last_close_pgoff=0 unmapped_last_close_pages=3 old_held_readers=1 old_held_vmas=0 old_held_opens=1 old_held_closes=1 old_held_f
- `px1-mapping-copy-short-20261010a/console.log.gz`: [    1.742948] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-mapping-copy-short-20261010a/console.log.gz`: [    1.769893] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-mapping-copy-short-20261010a/console.log.gz`: [    1.955447] busybox (72) used greatest stack depth: 13488 bytes left
- `px1-mapping-copy-short-20261010a/summary.txt.gz`: PX1_CLIENT cases=32 status=pass
- `px1-mapping-copy-short-20261010a/summary.txt.gz`: [    4.755948] PX1_RESULT created=32 freed=32 live=0 wrong_layout=0 reader_releases=32 dirty_releases=0 mappings_opened=32 mappings_closed=32 map_faults=64 map_stores=0 pages_allocated=96 pages_freed=96 gated_faults=32 timer_wakes=32 copy_calls=32 short_copies=32 unmap_calls=32 closes_during_fault=32 pin_gets=32 pin_puts=32 retry_returns=32
- `px1-mapping-copy-short-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](px1-mapping-copy-short-20261010a.001.csv) records native KVM user-copy controls where an old mapping is removed during a gated fault and the retry has no replacement mapping. Per-case fields preserve completed prefixes, zeroing versus nonzeroing copy behavior, destination alignment and checks outside the requested range. The client reports success with short copies and no live objects in final accounting. This records Linux copy and mapping lifetimes for the saved image and CPU features, with no compiled eBPF or arbitrary-interleaving claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-mapping-copy-short-20261010a.001.csv](px1-mapping-copy-short-20261010a.001.csv), [px1-mapping-copy-short-20261010a.002.csv](px1-mapping-copy-short-20261010a.002.csv).
