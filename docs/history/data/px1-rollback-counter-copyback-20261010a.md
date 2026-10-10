# px1-rollback-counter-copyback-20261010a

Recorded 2026-10-10 from `results/px1-rollback-counter-copyback-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 rollback counter copyback 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-rollback-counter-copyback-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rollback-counter-copyback-20261010a/console.log.gz`: [    2.486497] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-rollback-counter-copyback-20261010a/console.log.gz`: [    2.506218] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-rollback-counter-copyback-20261010a/console.log.gz`: [    2.761688] PX1_ROW index=0 method=0 phase=0 old_delta=7 new_delta=3 repeat=0 old_gen=1 new_gen=2 owner_gen=1 old_return=107 new_return=103 snap_old=107 snap_new=103 merge_seen=107 merge_result=107 final=107 oracle_new_return=103 oracle_old_return=110 oracle_final=110 final_match=0 old_return_match=0 new_return_match=1 missing=3 old_refs=2 new_refs=2 new_refs_after_drop=1 new_freed_after_drop=0 old_refs_final=1 old_free_value=107 new_free_value=103 old_freed=1 new_freed=1 errors=0 publish_ns=2363197940 new_update_ns=2363616680 old_update_ns=2363837340 snapshot_ns=2364211730 merge_begin_ns=2364211770 merge_end_ns=2364211900 merge_
- `px1-rollback-counter-copyback-20261010a/summary.txt.gz`: [    7.508429] PX1_ROW index=95 method=3 phase=2 old_delta=19 new_delta=11 repeat=1 old_gen=1 new_gen=2 owner_gen=1 old_return=130 new_return=111 snap_old=100 snap_new=111 merge_seen=100 merge_result=111 final=130 oracle_new_return=111 oracle_old_return=130 oracle_final=130 final_match=1 old_return_match=1 new_return_match=1 missing=0 old_refs=2 new_refs=2 new_refs_after_drop=1 new_freed_after_drop=0 old_refs_final=1 old_free_value=130 new_free_value=111 old_freed=1 new_freed=1 errors=0 publish_ns=7107589679 new_update_ns=7107729299 old_update_ns=7107795759 snapshot_ns=7107745699 merge_begin_ns=7107745869 merge_end_ns=7107745909 mer
- `px1-rollback-counter-copyback-20261010a/summary.txt.gz`: [    7.527125] PX1_RESULT cases=96 status=pass
- `px1-rollback-counter-copyback-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-rollback-counter-copyback-20261010a.001.csv](px1-rollback-counter-copyback-20261010a.001.csv).
