# px1-pipe-fresh-writer-merge-20261010b

Recorded 2026-10-10 from `results/px1-pipe-fresh-writer-merge-20261010b`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 pipe fresh writer merge 20261010b. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-pipe-fresh-writer-merge-20261010b/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-fresh-writer-merge-20261010b/summary.txt`: PX1_CLIENT cases=24 old_writes=72 fresh_attempts=24 merged=16 rejected=8 received_bytes=295168 status=pass
- `px1-pipe-fresh-writer-merge-20261010b/console.log.gz`: PX1_CLIENT cases=24 old_writes=72 fresh_attempts=24 merged=16 rejected=8 received_bytes=295168 status=pass
- `px1-pipe-fresh-writer-merge-20261010b/summary.txt`: PX1_ROW index=0 writers=3 chunk_bytes=1 fresh_request_bytes=1 hold_ms=3 repeat=0 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=73 worker0_calls=1 worker0_returns=1 worker0_result=1 worker0_begin_ns=1158404459 worker0_end_ns=1160908819 worker1_pid=74 worker1_calls=1 worker1_returns=1 worker1_result=1 worker1_begin_ns=1159084929 worker1_end_ns=1161684439 worker2_pid=75 worker2_calls=1 worker2_returns=1 worker2_result=1 worker2_begin_ns=1160714069 worker2_end_ns=1167429179 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2 parked_bytes=819
- `px1-pipe-fresh-writer-merge-20261010b/summary.txt`: PX1_ROW index=1 writers=3 chunk_bytes=1 fresh_request_bytes=1 hold_ms=3 repeat=1 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=76 worker0_calls=1 worker0_returns=1 worker0_result=1 worker0_begin_ns=1385305599 worker0_end_ns=1387526299 worker1_pid=78 worker1_calls=1 worker1_returns=1 worker1_result=1 worker1_begin_ns=1386825119 worker1_end_ns=1387538219 worker2_pid=79 worker2_calls=1 worker2_returns=1 worker2_result=1 worker2_begin_ns=1387220509 worker2_end_ns=1391185889 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2 parked_bytes=819
- `px1-pipe-fresh-writer-merge-20261010b/summary.txt`: PX1_ROW index=2 writers=3 chunk_bytes=1 fresh_request_bytes=1 hold_ms=20 repeat=0 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=80 worker0_calls=1 worker0_returns=1 worker0_result=1 worker0_begin_ns=1500797499 worker0_end_ns=1504549579 worker1_pid=81 worker1_calls=1 worker1_returns=1 worker1_result=1 worker1_begin_ns=1501260659 worker1_end_ns=1504680219 worker2_pid=82 worker2_calls=1 worker2_returns=1 worker2_result=1 worker2_begin_ns=1504372269 worker2_end_ns=1524929079 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2 parked_bytes=81
- `px1-pipe-fresh-writer-merge-20261010b/summary.txt.gz`: PX1_ROW index=23 writers=3 chunk_bytes=4096 fresh_request_bytes=7 hold_ms=20 repeat=1 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=145 worker0_calls=1 worker0_returns=1 worker0_result=4096 worker0_begin_ns=6110126049 worker0_end_ns=6110958279 worker1_pid=146 worker1_calls=1 worker1_returns=1 worker1_result=4096 worker1_begin_ns=6110455959 worker1_end_ns=6111073899 worker2_pid=147 worker2_calls=1 worker2_returns=1 worker2_result=4096 worker2_begin_ns=6110749739 worker2_end_ns=6131407209 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2
- `px1-pipe-fresh-writer-merge-20261010b/summary.txt.gz`: PX1_CLIENT cases=24 old_writes=72 fresh_attempts=24 merged=16 rejected=8 received_bytes=295168 status=pass
- `px1-pipe-fresh-writer-merge-20261010b/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-pipe-fresh-writer-merge-20261010b.001.csv](px1-pipe-fresh-writer-merge-20261010b.001.csv), [px1-pipe-fresh-writer-merge-20261010b.002.csv](px1-pipe-fresh-writer-merge-20261010b.002.csv), [px1-pipe-fresh-writer-merge-20261010b.003.csv](px1-pipe-fresh-writer-merge-20261010b.003.csv).
