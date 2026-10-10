# px1-wait-transfer-pending-wake-20261010b

Recorded 2026-10-10 from `results/px1-wait-transfer-pending-wake-20261010b`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 wait transfer pending wake 20261010b. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-wait-transfer-pending-wake-20261010b/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-wait-transfer-pending-wake-20261010b/console.log.gz`: [    2.134726] kwatchdog (64) used greatest stack depth: 15208 bytes left
- `px1-wait-transfer-pending-wake-20261010b/console.log.gz`: [    2.355485] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-wait-transfer-pending-wake-20261010b/console.log.gz`: [    2.389827] busybox (69) used greatest stack depth: 13848 bytes left
- `px1-wait-transfer-pending-wake-20261010b/summary.txt.gz`: [    4.462259] PX1_ROW index=47 method=2 event=1 timeout_ms=60 repeat=3 timeout_jiffies=60 parked_state=2 parked_on_cpu=0 before_flags=2 transferred_flags=2 old_members=0 new_members=1 same_callback=1 same_task=1 wake_result=0 calls=1 old_calls=1 new_calls=0 callback_return=0 target_state=2 remaining=60 pending_consumed=1 expired=0 after_flags=0 after_state=0 empty_old=1 empty_new=1 old_self_linked=1 migrate_begin_ns=4080868670 migrate_end_ns=4080868740 migrate_ns=70 wait_begin_ns=4080881800 wait_end_ns=4080881870 wait_ns=70
- `px1-wait-transfer-pending-wake-20261010b/summary.txt.gz`: [    4.474879] PX1_RESULT cases=48 status=pass
- `px1-wait-transfer-pending-wake-20261010b/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-wait-transfer-pending-wake-20261010b.001.csv](px1-wait-transfer-pending-wake-20261010b.001.csv).
