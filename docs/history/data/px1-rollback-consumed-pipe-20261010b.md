# px1-rollback-consumed-pipe-20261010b

Recorded 2026-10-10 from `results/px1-rollback-consumed-pipe-20261010b`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/rollback-consumed-pipe/README.md](../../../experiments/proto/rollback-consumed-pipe/README.md):

> **Raw paths.** `results/px1-rollback-consumed-pipe-20261010a/` retains a failed
> client build and its source, 3,112 compressed bytes; no guest ran in that
> attempt. `results/px1-rollback-consumed-pipe-20261010b/` retains the passing
> build/KVM output, 20,674 compressed bytes. The adjacent 22,761-byte CSV includes
> all cases, verdicts, totals, the build failure and one exact serial reassembly.
> Raw is retained. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-rollback-consumed-pipe-20261010b/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rollback-consumed-pipe-20261010b/console.log.gz`: PX1_ROW index=0 method=0 bytes=1 pattern=0 consume=0 repeat=0 initial_write=1 discarded_bytes=0 discarded_packed=0 discard_calls=0 discard_terminal=0 retry_write=1 failure=-5 candidate_generation=2 candidate_counter=101 candidate_status=0 candidate_result=1 restored_generation=1 restored_counter=100 restored_status=-115 restored_result=-1 final_generation=1 final_counter=101 final_status=0 final_result=1 errors=0 initial_begin_ns=1680535220 initial_end_ns=1680538590 initial_ns=3370 rollback_begin_ns=1681661450 rollback_end_ns=1681661680 rollback_ns=230 retry_begin_ns=1681662080 retry_end_ns=1681663340 retry_ns=1260 early_bytes=0 ear
- `px1-rollback-consumed-pipe-20261010b/console.log.gz`: PX1_ROW index=1 method=0 bytes=1 pattern=0 consume=0 repeat=1 initial_write=1 discarded_bytes=0 discarded_packed=0 discard_calls=0 discard_terminal=0 retry_write=1 failure=-5 candidate_generation=2 candidate_counter=101 candidate_status=0 candidate_result=1 restored_generation=1 restored_counter=100 restored_status=-115 restored_result=-1 final_generation=1 final_counter=101 final_status=0 final_result=1 errors=0 initial_begin_ns=1682202540 initial_end_ns=1682203620 initial_ns=1080 rollback_begin_ns=1682306810 rollback_end_ns=1682306840 rollback_ns=30 retry_begin_ns=1682307150 retry_end_ns=1682307950 retry_ns=800 early_bytes=0 early
- `px1-rollback-consumed-pipe-20261010b/console.log.gz`: [    1.914949] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-rollback-consumed-pipe-20261010b/console.log.gz`: [    1.933978] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-rollback-consumed-pipe-20261010b/console.log.gz`: [    2.054060] busybox (72) used greatest stack depth: 13800 bytes left
- `px1-rollback-consumed-pipe-20261010b/summary.txt.gz`: PX1_CLIENT cases=72 received_bytes=424 discarded_bytes=56 mismatches=40 status=pass
- `px1-rollback-consumed-pipe-20261010b/summary.txt.gz`: [    3.497232] PX1_RESULT cases=72 status=pass
- `px1-rollback-consumed-pipe-20261010b/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-rollback-consumed-pipe-20261010b.001.csv](px1-rollback-consumed-pipe-20261010b.001.csv).
