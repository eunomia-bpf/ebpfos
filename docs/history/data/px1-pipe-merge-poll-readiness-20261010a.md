# px1-pipe-merge-poll-readiness-20261010a

Recorded 2026-10-10 from `results/px1-pipe-merge-poll-readiness-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 pipe merge poll readiness 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-pipe-merge-poll-readiness-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-merge-poll-readiness-20261010a/summary.txt`: PX1_CLIENT cases=24 old_writes=72 fresh_attempts=24 merged=16 rejected=8 received_bytes=295168 status=pass
- `px1-pipe-merge-poll-readiness-20261010a/console.log.gz`: PX1_CLIENT cases=24 old_writes=72 fresh_attempts=24 merged=16 rejected=8 received_bytes=295168 status=pass
- `px1-pipe-merge-poll-readiness-20261010a/summary.txt`: PX1_ROW index=0 writers=3 chunk_bytes=1 fresh_request_bytes=1 hold_ms=3 repeat=0 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=72 worker0_calls=1 worker0_returns=1 worker0_result=1 worker0_begin_ns=935970470 worker0_end_ns=937822240 worker1_pid=73 worker1_calls=1 worker1_returns=1 worker1_result=1 worker1_begin_ns=936611500 worker1_end_ns=937900870 worker2_pid=74 worker2_calls=1 worker2_returns=1 worker2_result=1 worker2_begin_ns=937437500 worker2_end_ns=941164940 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2 parked_bytes=8192 park
- `px1-pipe-merge-poll-readiness-20261010a/summary.txt`: PX1_ROW index=1 writers=3 chunk_bytes=1 fresh_request_bytes=1 hold_ms=3 repeat=1 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=76 worker0_calls=1 worker0_returns=1 worker0_result=1 worker0_begin_ns=1171167350 worker0_end_ns=1172501360 worker1_pid=77 worker1_calls=1 worker1_returns=1 worker1_result=1 worker1_begin_ns=1171833910 worker1_end_ns=1172543940 worker2_pid=78 worker2_calls=1 worker2_returns=1 worker2_result=1 worker2_begin_ns=1172211910 worker2_end_ns=1175795340 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2 parked_bytes=819
- `px1-pipe-merge-poll-readiness-20261010a/summary.txt`: PX1_ROW index=2 writers=3 chunk_bytes=1 fresh_request_bytes=1 hold_ms=20 repeat=0 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=79 worker0_calls=1 worker0_returns=1 worker0_result=1 worker0_begin_ns=1526979210 worker0_end_ns=1532780880 worker1_pid=80 worker1_calls=1 worker1_returns=1 worker1_result=1 worker1_begin_ns=1529290580 worker1_end_ns=1532898180 worker2_pid=81 worker2_calls=1 worker2_returns=1 worker2_result=1 worker2_begin_ns=1532572010 worker2_end_ns=1553168460 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2 parked_bytes=81
- `px1-pipe-merge-poll-readiness-20261010a/console.log.gz`: [    8.651629] PX1_RESULT cases=24 status=pass
- `px1-pipe-merge-poll-readiness-20261010a/extraction-failure.json.gz`: reason=Two exact kernel console messages split otherwise complete client rows; first row contains 302 of 484 fields before the message.
- `px1-pipe-merge-poll-readiness-20261010a/extraction-failure-replay.log.gz`: AssertionError: (302, 'PX1_ROW index=0 writers=3 chunk_bytes=1 fresh_request_bytes=1 hold_ms=3 repeat=0 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 worker0_pid=72 worker0_calls=1 worker0_returns=1 worker0_result=1 worker0_begin_ns=935970470 worker0_end_ns=937822240 worker1_pid=73 worker1_calls=1 worker1_returns=1 worker1_result=1 worker1_begin_ns=936611500 worker1_end_ns=937900870 worker2_pid=74 worker2_calls=1 worker2_returns=1 worker2_result=1 worker2_begin_ns=937437500 worker2_end_ns=941164940 parked_ring_size=2 parked_max_usage=2 parked_nr_accounted=2 parked_head=2 parked_tail=0 parked_slots=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-pipe-merge-poll-readiness-20261010a.001.csv](px1-pipe-merge-poll-readiness-20261010a.001.csv), [px1-pipe-merge-poll-readiness-20261010a.002.csv](px1-pipe-merge-poll-readiness-20261010a.002.csv), [px1-pipe-merge-poll-readiness-20261010a.003.csv](px1-pipe-merge-poll-readiness-20261010a.003.csv).
