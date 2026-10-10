# px1-exit-rcu-descendants-20261010b

Recorded 2026-10-10 from `results/px1-exit-rcu-descendants-20261010b`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 exit rcu descendants 20261010b. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-exit-rcu-descendants-20261010b/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-exit-rcu-descendants-20261010b/summary.txt`: PX1_ROW index=0 depth=1 hold_ms=0 repeat=0 tid=73 opened_tid=73 opens=1 release_begin_ns=1610637399 release_end_ns=1610637869 release_tid=73 release_mm_null=1 release_pf_exiting=1 gp_begin_ns=1610753729 gp_end_ns=1615200119 dead_polls=2 barriers=2 errors=0 private_fd=6 parent_fd_result=-1 parent_fd_errno=9 trigger_ns=1605524839 join_begin_ns=1605550029 join_end_ns=1610636539 hold_begin_ns=1615203679 hold_end_ns=1615204279 joined_state=0 joined_on_cpu=1 joined_enqueued=1 joined_started=0 joined_finished=0 joined_observed_ns=1610638519 dead_state=128 dead_on_cpu=0 dead_enqueued=1 dead_started=0 dead_finished=0 dead_observed_ns=1610752
- `px1-exit-rcu-descendants-20261010b/summary.txt`: PX1_ROW index=1 depth=1 hold_ms=0 repeat=1 tid=75 opened_tid=75 opens=1 release_begin_ns=1690861829 release_end_ns=1690862659 release_tid=75 release_mm_null=1 release_pf_exiting=1 gp_begin_ns=1690882599 gp_end_ns=1695169609 dead_polls=1 barriers=2 errors=0 private_fd=6 parent_fd_result=-1 parent_fd_errno=9 trigger_ns=1690772489 join_begin_ns=1690793779 join_end_ns=1690879609 hold_begin_ns=1695172089 hold_end_ns=1695172849 joined_state=128 joined_on_cpu=0 joined_enqueued=1 joined_started=0 joined_finished=0 joined_observed_ns=1690881389 dead_state=128 dead_on_cpu=0 dead_enqueued=1 dead_started=0 dead_finished=0 dead_observed_ns=16908
- `px1-exit-rcu-descendants-20261010b/summary.txt`: PX1_ROW index=2 depth=1 hold_ms=0 repeat=2 tid=76 opened_tid=76 opens=1 release_begin_ns=1760535549 release_end_ns=1760535829 release_tid=76 release_mm_null=1 release_pf_exiting=1 gp_begin_ns=1760695069 gp_end_ns=1764104489 dead_polls=2 barriers=2 errors=0 private_fd=6 parent_fd_result=-1 parent_fd_errno=9 trigger_ns=1760408169 join_begin_ns=1760432809 join_end_ns=1760537459 hold_begin_ns=1764106489 hold_end_ns=1764106819 joined_state=0 joined_on_cpu=1 joined_enqueued=1 joined_started=0 joined_finished=0 joined_observed_ns=1760538629 dead_state=128 dead_on_cpu=0 dead_enqueued=1 dead_started=0 dead_finished=0 dead_observed_ns=1760693
- `px1-exit-rcu-descendants-20261010b/summary.txt.gz`: PX1_CLIENT cases=36 callbacks=84 status=pass
- `px1-exit-rcu-descendants-20261010b/summary.txt.gz`: [    5.032407] PX1_RESULT cases=36 status=pass
- `px1-exit-rcu-descendants-20261010b/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-exit-rcu-descendants-20261010b.001.csv](px1-exit-rcu-descendants-20261010b.001.csv), [px1-exit-rcu-descendants-20261010b.002.csv](px1-exit-rcu-descendants-20261010b.002.csv).
