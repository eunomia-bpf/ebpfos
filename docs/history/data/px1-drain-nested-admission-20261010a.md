# px1-drain-nested-admission-20261010a

Recorded 2026-10-10 from `results/px1-drain-nested-admission-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 drain nested admission 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-drain-nested-admission-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-drain-nested-admission-20261010a/summary.txt`: [    3.065283] PX1_ROW index=0 policy=0 path=0 hold_ms=3 repeat=0 blocked=1 observed_active=1 observed_nested_wait=1 observed_late_wait=1 observed_root_done=0 observed_published=0 observed_closed=1 wait_entries=2 rescued=1 root_gen=1 nested_gen=1 late_gen=2 publish_active=0 final_active=0 peak=2 nested_returned=1 root_returned=1 late_returned=1 published=1 errors=0 close_ns=2619212560 nested_begin_ns=2637170890 nested_end_ns=2645069330 nested_wait_ns=7898440 observe_begin_ns=2641194510 observe_end_ns=2644931570 observe_ns=3737060 rescue_ns=2644931710 publish_ns=2645149510 drain_ns=25936950 reopen_ns=2645299810
- `px1-drain-nested-admission-20261010a/summary.txt`: [    3.102092] PX1_ROW index=1 policy=0 path=0 hold_ms=3 repeat=1 blocked=1 observed_active=1 observed_nested_wait=1 observed_late_wait=1 observed_root_done=0 observed_published=0 observed_closed=1 wait_entries=2 rescued=1 root_gen=1 nested_gen=1 late_gen=2 publish_active=0 final_active=0 peak=2 nested_returned=1 root_returned=1 late_returned=1 published=1 errors=0 close_ns=2674588240 nested_begin_ns=2676506590 nested_end_ns=2681984080 nested_wait_ns=5477490 observe_begin_ns=2676556400 observe_end_ns=2679732950 observe_ns=3176550 rescue_ns=2679733440 publish_ns=2682211000 drain_ns=7622760 reopen_ns=2682284540
- `px1-drain-nested-admission-20261010a/summary.txt`: [    3.143590] PX1_ROW index=2 policy=0 path=0 hold_ms=3 repeat=2 blocked=1 observed_active=1 observed_nested_wait=1 observed_late_wait=1 observed_root_done=0 observed_published=0 observed_closed=1 wait_entries=2 rescued=1 root_gen=1 nested_gen=1 late_gen=2 publish_active=0 final_active=0 peak=2 nested_returned=1 root_returned=1 late_returned=1 published=1 errors=0 close_ns=2717759390 nested_begin_ns=2720282460 nested_end_ns=2723588380 nested_wait_ns=3305920 observe_begin_ns=2720331300 observe_end_ns=2723495080 observe_ns=3163780 rescue_ns=2723495220 publish_ns=2723700780 drain_ns=5941390 reopen_ns=2723759960
- `px1-drain-nested-admission-20261010a/console.log.gz`: [    2.807502] busybox (68) used greatest stack depth: 13840 bytes left
- `px1-drain-nested-admission-20261010a/console.log.gz`: [    5.416013] PX1_RESULT cases=48 status=pass
- `px1-drain-nested-admission-20261010a/console.log.gz`: [    5.424741] busybox (72) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-drain-nested-admission-20261010a.001.csv](px1-drain-nested-admission-20261010a.001.csv).
