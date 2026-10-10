# px1-pipe-empty-page-cache-20261010a

Recorded 2026-10-10 from `results/px1-pipe-empty-page-cache-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/pipe-empty-page-cache/README.md](../../../experiments/proto/pipe-empty-page-cache/README.md):

> **Evidence.** Analysis, key CSV, and
> lesson.
> Raw: `results/px1-pipe-empty-page-cache-20261010a/`, five retained gzip files,
> 39,665 bytes. The adjacent CSV contains 75 records, 63,719 bytes. The first
> build, KVM execution and extraction passed; all rows are intact.

Recorded command/input/tool observations:

- `px1-pipe-empty-page-cache-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-empty-page-cache-20261010a/console.log.gz`: [    3.378788] kwatchdog (69) used greatest stack depth: 15616 bytes left
- `px1-pipe-empty-page-cache-20261010a/console.log.gz`: [    3.418843] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-pipe-empty-page-cache-20261010a/console.log.gz`: [    3.445543] busybox (70) used greatest stack depth: 13848 bytes left
- `px1-pipe-empty-page-cache-20261010a/summary.txt.gz`: PX1_CLIENT cases=72 original_reuses=36 alias_reuses=36 empty_cache_cases=54 received_bytes=369360 status=pass
- `px1-pipe-empty-page-cache-20261010a/summary.txt.gz`: [   32.458290] PX1_RESULT cases=72 calls=1296 graces=72 status=pass
- `px1-pipe-empty-page-cache-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-pipe-empty-page-cache-20261010a.001.csv](px1-pipe-empty-page-cache-20261010a.001.csv), [px1-pipe-empty-page-cache-20261010a.002.csv](px1-pipe-empty-page-cache-20261010a.002.csv), [px1-pipe-empty-page-cache-20261010a.003.csv](px1-pipe-empty-page-cache-20261010a.003.csv), [px1-pipe-empty-page-cache-20261010a.004.csv](px1-pipe-empty-page-cache-20261010a.004.csv), [px1-pipe-empty-page-cache-20261010a.005.csv](px1-pipe-empty-page-cache-20261010a.005.csv).
