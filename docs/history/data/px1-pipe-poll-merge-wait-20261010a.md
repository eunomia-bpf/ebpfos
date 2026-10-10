# px1-pipe-poll-merge-wait-20261010a

Recorded 2026-10-10 from `results/px1-pipe-poll-merge-wait-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 pipe poll merge wait 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-pipe-poll-merge-wait-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-poll-merge-wait-20261010a/summary.txt`: PX1_CLIENT cases=24 polls=24 fresh_attempts=24 merged=16 rejected=8 received_bytes=131200 status=pass
- `px1-pipe-poll-merge-wait-20261010a/console.log.gz`: PX1_CLIENT cases=24 polls=24 fresh_attempts=24 merged=16 rejected=8 received_bytes=131200 status=pass
- `px1-pipe-poll-merge-wait-20261010a/summary.txt`: PX1_ROW index=0 seed_request_bytes=1 fresh_request_bytes=1 hold_ms=3 repeat=0 poll_tid=73 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 initial_ring_size=2 initial_max_usage=2 initial_head=2 initial_tail=0 initial_slots=2 initial_bytes=4097 initial_poll_usage=0 initial_waiters=0 initial_state=-1 initial_on_cpu=-1 initial_nvcsw=0 initial_entry_retained=0 initial_function_retained=0 initial_private_retained=0 initial_task_matches=0 initial_file_matches=0 initial_exclusive=0 initial_key=0 initial_triggered=0 initial_observed_ns=1539717579 initial_buffer0_offset=0 initial_buffer0_len=4096 initial_buffer
- `px1-pipe-poll-merge-wait-20261010a/summary.txt`: PX1_ROW index=1 seed_request_bytes=1 fresh_request_bytes=1 hold_ms=3 repeat=1 poll_tid=74 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 initial_ring_size=2 initial_max_usage=2 initial_head=2 initial_tail=0 initial_slots=2 initial_bytes=4097 initial_poll_usage=0 initial_waiters=0 initial_state=-1 initial_on_cpu=-1 initial_nvcsw=0 initial_entry_retained=0 initial_function_retained=0 initial_private_retained=0 initial_task_matches=0 initial_file_matches=0 initial_exclusive=0 initial_key=0 initial_triggered=0 initial_observed_ns=1644636649 initial_buffer0_offset=0 initial_buffer0_len=4096 initial_buffer
- `px1-pipe-poll-merge-wait-20261010a/summary.txt`: PX1_ROW index=2 seed_request_bytes=1 fresh_request_bytes=1 hold_ms=20 repeat=0 poll_tid=76 files_distinct=1 pipe_shared=1 ops_equal=1 original_nonblock=0 fresh_nonblock=1 initial_ring_size=2 initial_max_usage=2 initial_head=2 initial_tail=0 initial_slots=2 initial_bytes=4097 initial_poll_usage=0 initial_waiters=0 initial_state=-1 initial_on_cpu=-1 initial_nvcsw=0 initial_entry_retained=0 initial_function_retained=0 initial_private_retained=0 initial_task_matches=0 initial_file_matches=0 initial_exclusive=0 initial_key=0 initial_triggered=0 initial_observed_ns=1747211689 initial_buffer0_offset=0 initial_buffer0_len=4096 initial_buffe
- `px1-pipe-poll-merge-wait-20261010a/console.log.gz`: [    4.395397] client (72) used greatest stack depth: 13688 bytes left
- `px1-pipe-poll-merge-wait-20261010a/console.log.gz`: [    4.397781] PX1_RESULT cases=24 status=pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-pipe-poll-merge-wait-20261010a.001.csv](px1-pipe-poll-merge-wait-20261010a.001.csv).
