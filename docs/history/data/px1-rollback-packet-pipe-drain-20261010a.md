# px1-rollback-packet-pipe-drain-20261010a

Recorded 2026-10-10 from `results/px1-rollback-packet-pipe-drain-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 rollback packet pipe drain 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-rollback-packet-pipe-drain-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rollback-packet-pipe-drain-20261010a/summary.txt`: PX1_ROW index=0 method=0 packet=0 order=0 own_bytes=1 other_bytes=1 pattern=0 repeat=0 own_write=1 discarded_bytes=2 discarded_lo=27457 discarded_hi=0 discard_calls=2 discard_result=-11 failure=-5 candidate_generation=2 candidate_counter=101 candidate_status=0 candidate_result=1 restored_generation=1 restored_counter=100 restored_status=-115 restored_result=-1 before_slots=1 before_bytes=2 before_flags=16 after_slots=0 after_bytes=0 removed_bytes=2 errors=0 write_begin_ns=885816420 write_end_ns=885818620 write_ns=2200 rollback_begin_ns=886188990 rollback_end_ns=886190940 rollback_ns=1950 other_write=1 other_errno=0 other_begin_ns=88
- `px1-rollback-packet-pipe-drain-20261010a/summary.txt`: PX1_ROW index=1 method=0 packet=0 order=0 own_bytes=1 other_bytes=1 pattern=0 repeat=1 own_write=1 discarded_bytes=2 discarded_lo=27457 discarded_hi=0 discard_calls=2 discard_result=-11 failure=-5 candidate_generation=2 candidate_counter=101 candidate_status=0 candidate_result=1 restored_generation=1 restored_counter=100 restored_stat[    1.305071] input: ImExPS/2 Generic Explorer Mouse as /devices/platform/i8042/serio1/input/input3
- `px1-rollback-packet-pipe-drain-20261010a/summary.txt`: PX1_ROW index=2 method=0 packet=0 order=0 own_bytes=1 other_bytes=1 pattern=1 repeat=0 own_write=1 discarded_bytes=2 discarded_lo=28762 discarded_hi=0 discard_calls=2 discard_result=-11 failure=-5 candidate_generation=2 candidate_counter=101 candidate_status=0 candidate_result=1 restored_generation=1 restored_counter=100 restored_status=-115 restored_result=-1 before_slots=1 before_bytes=2 before_flags=16 after_slots=0 after_bytes=0 removed_bytes=2 errors=0 write_begin_ns=908873780 write_end_ns=908874960 write_ns=1180 rollback_begin_ns=909107470 rollback_end_ns=909108500 rollback_ns=1030 other_write=1 other_errno=0 other_begin_ns=90
- `px1-rollback-packet-pipe-drain-20261010a/summary.txt.gz`: PX1_ROW index=191 method=2 packet=1 order=1 own_bytes=7 other_bytes=5 pattern=1 repeat=1 own_write=0 discarded_bytes=0 discarded_lo=0 discarded_hi=0 discard_calls=0 discard_result=0 failure=-5 candidate_generation=2 candidate_counter=107 candidate_status=-115 candidate_result=-1 restored_generation=1 restored_counter=100 restored_status=-115 restored_result=-1 before_slots=1 before_bytes=5 before_flags=8 after_slots=1 after_bytes=5 removed_bytes=0 errors=0 write_begin_ns=0 write_end_ns=0 write_ns=0 rollback_begin_ns=4879623349 rollback_end_ns=4879623389 rollback_ns=40 other_write=5 other_errno=0 other_begin_ns=4879481319 other_end_n
- `px1-rollback-packet-pipe-drain-20261010a/summary.txt.gz`: PX1_CLIENT cases=192 received_bytes=400 discarded_bytes=672 removed_bytes=688 mismatches=96 status=pass
- `px1-rollback-packet-pipe-drain-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-rollback-packet-pipe-drain-20261010a.001.csv](px1-rollback-packet-pipe-drain-20261010a.001.csv), [px1-rollback-packet-pipe-drain-20261010a.002.csv](px1-rollback-packet-pipe-drain-20261010a.002.csv), [px1-rollback-packet-pipe-drain-20261010a.003.csv](px1-rollback-packet-pipe-drain-20261010a.003.csv).
