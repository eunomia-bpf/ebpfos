# px1-notifier-sleeping-unregister-20261010c

Recorded 2026-10-10 from `results/px1-notifier-sleeping-unregister-20261010c`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 notifier sleeping unregister 20261010c. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-notifier-sleeping-unregister-20261010c/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-notifier-sleeping-unregister-20261010c/summary.txt`: [    3.751558] PX1_FAIL index=16 kind=1 error=-110
- `px1-notifier-sleeping-unregister-20261010c/summary.txt`: [    6.054998] PX1_FAIL index=16 kind=1 error=-110
- `px1-notifier-sleeping-unregister-20261010c/summary.txt`: [    1.998192] PX1_ROW index=0 kind=0 hold_ms=3 repeat=0 phase_empty=0 writer_waiting=1 held_active=1 held_entries=1 held_value=1 held_unregistered=0 late_returned=0 observed_empty=0 observed_active=1 observed_value=1 observed_unregistered=0 before_value=1 after_value=101 wake_value=100 wake_active=1 wake_unregistered=0 unregister_rc=0 first_rc=1 late_rc=0 final_rc=0 final_entries=1 final_completed=1 final_active=0 final_value=101 final_empty=1 callback_stored=1 errors=0 entry_ns=1597110099 body_end_ns=1607229859 first_begin_ns=1597108719 first_end_ns=1607267899 late_begin_ns=1598877389 late_end_ns=1607342269 unregister_begin_ns=159
- `px1-notifier-sleeping-unregister-20261010c/summary.txt`: [    2.032316] PX1_ROW index=1 kind=0 hold_ms=3 repeat=1 phase_empty=0 writer_waiting=1 held_active=1 held_entries=1 held_value=1 held_unregistered=0 late_returned=0 observed_empty=0 observed_active=1 observed_value=1 observed_unregistered=0 before_value=1 after_value=101 wake_value=100 wake_active=1 wake_unregistered=0 unregister_rc=0 first_rc=1 late_rc=0 final_rc=0 final_entries=1 final_completed=1 final_active=0 final_value=101 final_empty=1 callback_stored=1 errors=0 entry_ns=1629790099 body_end_ns=1641234039 first_begin_ns=1629789159 first_end_ns=1641262859 late_begin_ns=1632495369 late_end_ns=1641432849 unregister_begin_ns=163
- `px1-notifier-sleeping-unregister-20261010c/summary.txt`: [    2.069431] PX1_ROW index=2 kind=0 hold_ms=3 repeat=2 phase_empty=0 writer_waiting=1 held_active=1 held_entries=1 held_value=1 held_unregistered=0 late_returned=0 observed_empty=0 observed_active=1 observed_value=1 observed_unregistered=0 before_value=1 after_value=101 wake_value=100 wake_active=1 wake_unregistered=0 unregister_rc=0 first_rc=1 late_rc=0 final_rc=0 final_entries=1 final_completed=1 final_active=0 final_value=101 final_empty=1 callback_stored=1 errors=0 entry_ns=1662704809 body_end_ns=1678400349 first_begin_ns=1662703309 first_end_ns=1678430919 late_begin_ns=1669146619 late_end_ns=1678599939 unregister_begin_ns=166
- `px1-notifier-sleeping-unregister-20261010c/console.log.gz`: [    6.050304] PX1_DIAGNOSTIC index=16 kind=1 stage=final-joins error=-110 entries=1 active=0 completed=1 empty=1 unregister_done=0 first_done=0 late_done=0 head_offset=440 head_size=448
- `px1-notifier-sleeping-unregister-20261010c/console.log.gz`: [    6.054998] PX1_FAIL index=16 kind=1 error=-110
- `px1-notifier-sleeping-unregister-20261010c/console.log.gz`: [    6.073512] busybox (71) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-notifier-sleeping-unregister-20261010c.001.csv](px1-notifier-sleeping-unregister-20261010c.001.csv).
