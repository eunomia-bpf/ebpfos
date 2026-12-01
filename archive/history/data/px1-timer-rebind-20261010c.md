# px1-timer-rebind-20261010c

Recorded 2026-10-10 from `results/px1-timer-rebind-20261010c`. Run date 2026-10-10 (name); workstream PX1; stored allocation 28,672 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 timer rebind 20261010c. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-timer-rebind-20261010c/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-timer-rebind-20261010c/summary.txt`: [    2.139935] PX1_REBIND index=0 reload=1 old_first=1 old_last=2 future_first=2 future_last=2 timer_cpu=0 publish_ns=90 grace_ns=254009169 held_ns=250000379 active_after_grace=0 error=-22
- `px1-timer-rebind-20261010c/summary.txt`: [    2.144649] PX1_RESULT cases=0 expected_mixed_control=0 snapshot_cases=0 active=0 timer_pending=0 timer_code_ref=0 binding_code_ref=0 error=-22
- `px1-timer-rebind-20261010c/summary.txt`: [    2.466952] PX1_REBIND index=0 reload=1 old_first=1 old_last=2 future_first=2 future_last=2 timer_cpu=0 publish_ns=140 grace_ns=254053900 held_ns=250000720 active_after_grace=0 error=-22
- `px1-timer-rebind-20261010c/console.log.gz`: [    2.492589] busybox (72) used greatest stack depth: 13632 bytes left
- `px1-timer-rebind-20261010c:artifact-counts`: regular_files=4
- `px1-timer-rebind-20261010c:artifact-counts`: member_bytes=10625

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-timer-rebind-20261010c.001.csv](px1-timer-rebind-20261010c.001.csv).
