# px1-robust-futex-list-order-20261010a

Recorded 2026-10-10 from `results/px1-robust-futex-list-order-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 49,152 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 robust futex list order 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-robust-futex-list-order-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-robust-futex-list-order-20261010a/summary.txt`: PX1_ORDER index=0 policy=0 limit=2048 count=2048 a_index=2046 b_index=2047 swapped=0 pending_b=0 held=2147483720 a_after=3221225472 b_after=3221225472 dead_count=2048 held_count=0 omitted_index=2048 ref_dead_count=2048 ref_omitted_index=2048 payloads_retained=2048 relink_ns=0 rollback_ns=0 a_return_ns=1234210 b_return_ns=1270320 quiet_ns=0 manual_wake=0 manual_ns=0 ref_a_return_ns=778780 ref_b_return_ns=786250 ref_quiet_ns=0 ref_manual_wake=0 ref_manual_ns=0 head_checked=1 list_checked=1 owner_sleep_checked=1 owners_reaped=2 threads_joined=4 live_waiters=0 error=0
- `px1-robust-futex-list-order-20261010a/summary.txt`: PX1_ORDER index=1 policy=0 limit=2048 count=2048 a_index=2046 b_index=2047 swapped=0 pending_b=0 held=2147483726 a_after=3221225472 b_after=3221225472 dead_count=2048 held_count=0 omitted_index=2048 ref_dead_count=2048 ref_omitted_index=2048 payloads_retained=2048 relink_ns=0 rollback_ns=0 a_return_ns=672620 b_return_ns=690780 quiet_ns=0 manual_wake=0 manual_ns=0 ref_a_return_ns=718970 ref_b_return_ns=719440 ref_quiet_ns=0 ref_manual_wake=0 ref_manual_ns=0 head_checked=1 list_checked=1 owner_sleep_checked=1 owners_reaped=2 threads_joined=4 live_waiters=0 error=0
- `px1-robust-futex-list-order-20261010a/summary.txt`: PX1_ORDER index=2 policy=0 limit=2048 count=2048 a_index=2046 b_index=2047 swapped=0 pending_b=0 held=2147483733 a_after=3221225472 b_after=3221225472 dead_count=2048 held_count=0 omitted_index=2048 ref_dead_count=2048 ref_omitted_index=2048 payloads_retained=2048 relink_ns=0 rollback_ns=0 a_return_ns=840100 b_return_ns=860160 quiet_ns=0 manual_wake=0 manual_ns=0 ref_a_return_ns=983350 ref_b_return_ns=1002680 ref_quiet_ns=0 ref_manual_wake=0 ref_manual_ns=0 head_checked=1 list_checked=1 owner_sleep_checked=1 owners_reaped=2 threads_joined=4 live_waiters=0 error=0
- `px1-robust-futex-list-order-20261010a/analysis.json`: records[35].error=0
- `px1-robust-futex-list-order-20261010a:artifact-counts`: regular_files=6
- `px1-robust-futex-list-order-20261010a:artifact-counts`: member_bytes=69714

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-robust-futex-list-order-20261010a.001.csv](px1-robust-futex-list-order-20261010a.001.csv).
