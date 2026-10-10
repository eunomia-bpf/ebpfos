# px1-user-join-exit-release-20261010b

Recorded 2026-10-10 from `results/px1-user-join-exit-release-20261010b`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/user-join-exit-release/README.md](../../../experiments/proto/user-join-exit-release/README.md):

> **Evidence.** Analysis, 57-record CSV,
> extended lesson.
> Raw `results/px1-user-join-exit-release-20261010a/` and
> `results/px1-user-join-exit-release-20261010b/` retain 14 gzip files,
> 68,562 bytes total, including the first source and its scope withdrawal.

Recorded command/input/tool observations:

- `px1-user-join-exit-release-20261010b/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-user-join-exit-release-20261010b/console.log.gz`: [    2.588485] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-user-join-exit-release-20261010b/console.log.gz`: [    2.608786] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-user-join-exit-release-20261010b/console.log.gz`: [    2.932313] busybox (72) used greatest stack depth: 13800 bytes left
- `px1-user-join-exit-release-20261010b/summary.txt.gz`: PX1_CLIENT cases=24 paused=12 controls=12 user_joins=24 callbacks=24 first_graces=24 second_graces=24 status=pass
- `px1-user-join-exit-release-20261010b/summary.txt.gz`: [    6.135396] PX1_RESULT cases=24 status=pass
- `px1-user-join-exit-release-20261010b/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-user-join-exit-release-20261010b.001.csv](px1-user-join-exit-release-20261010b.001.csv), [px1-user-join-exit-release-20261010b.002.csv](px1-user-join-exit-release-20261010b.002.csv).
