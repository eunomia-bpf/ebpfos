# px1-completion-retry-pipe-effect-20261010a

Recorded 2026-10-10 from `results/px1-completion-retry-pipe-effect-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/completion-retry-pipe-effect/README.md](../../../experiments/proto/completion-retry-pipe-effect/README.md):

> **Raw path.** `results/px1-completion-retry-pipe-effect-20261010a/` is retained
> untracked and compressed. The first build and KVM run succeeded. Analysis and
> the adjacent 15,852-byte CSV retain all case data and two explicitly recorded
> serial-message reassemblies; raw is unchanged.

Recorded command/input/tool observations:

- `px1-completion-retry-pipe-effect-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-completion-retry-pipe-effect-20261010a/console.log.gz`: [    2.106374] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-completion-retry-pipe-effect-20261010a/console.log.gz`: [    2.125028] busybox (67) used greatest stack depth: 13848 bytes left
- `px1-completion-retry-pipe-effect-20261010a/console.log.gz`: Linux (none) 7.1.8-00269-gb809cfaaf37b-dirty #63[    2.139122] busybox (70) used greatest stack depth: 13808 bytes left
- `px1-completion-retry-pipe-effect-20261010a/summary.txt.gz`: PX1_ROW index=47 method=2 bytes=7 byte=90 all=1 repeat=1 captured_old=1 write_old=0 signal_old=0 same_owner=1 target_waiters=1 queued=1 parked_state=2 parked_on_cpu=0 remaining=100 first_status=0 first_result=7 old_status=-115 retried=0 producer_write=7 retry_write=0 final_status=0 final_result=7 old_final_status=-115 old_final_result=-1 old_done=0 new_done=4294967295 empty_old=1 empty_new=[    3.284024] PX1_RESULT cases=48 status=pass
- `px1-completion-retry-pipe-effect-20261010a/summary.txt.gz`: PX1_CLIENT cases=48 retries=16 received_bytes=256 status=pass
- `px1-completion-retry-pipe-effect-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-completion-retry-pipe-effect-20261010a.001.csv](px1-completion-retry-pipe-effect-20261010a.001.csv).
