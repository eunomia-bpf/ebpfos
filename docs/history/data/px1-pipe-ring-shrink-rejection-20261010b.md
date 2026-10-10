# px1-pipe-ring-shrink-rejection-20261010b

Recorded 2026-10-10 from `results/px1-pipe-ring-shrink-rejection-20261010b`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/pipe-ring-shrink-rejection/README.md](../../../experiments/proto/pipe-ring-shrink-rejection/README.md):

> **Evidence.** Analysis, key CSV,
> runtime lesson, and
> reporting lesson.
> Raw: `results/px1-pipe-ring-shrink-rejection-20261010a/` and
> `results/px1-pipe-ring-shrink-rejection-20261010b/`, thirteen retained gzip
> files, 58,991 bytes. The adjacent CSV contains 104 records, 78,437 bytes.
> The first run passed behavior checks but duplicated an input/snapshot field
> name. Its original client and failed host diagnostic are retained, and its
> 48 records are extracted by renaming only the first literal label. The
> corrected run needs no label repair. One exact console insertion in the
> first run is retained as a reversible JSON string.

Recorded command/input/tool observations:

- `px1-pipe-ring-shrink-rejection-20261010b/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-ring-shrink-rejection-20261010b/console.log.gz`: PX1_CLIENT cases=48 rejected=24 successful=24 tiny_rejected=8 cache_reuses=48 received_bytes=426672 status=pass
- `px1-pipe-ring-shrink-rejection-20261010b/summary.txt.gz`: PX1_CLIENT cases=48 rejected=24 successful=24 tiny_rejected=8 cache_reuses=48 received_bytes=426672 status=pass
- `px1-pipe-ring-shrink-rejection-20261010b/console.log.gz`: [    1.285705] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-pipe-ring-shrink-rejection-20261010b/console.log.gz`: [    1.297356] busybox (67) used greatest stack depth: 13848 bytes left
- `px1-pipe-ring-shrink-rejection-20261010b/console.log.gz`: [    2.454300] busybox (71) used greatest stack depth: 13800 bytes left
- `px1-pipe-ring-shrink-rejection-20261010b/summary.txt.gz`: [    8.686263] PX1_RESULT cases=48 calls=384 graces=48 ring_changes=24 status=pass
- `px1-pipe-ring-shrink-rejection-20261010b/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-pipe-ring-shrink-rejection-20261010b.001.csv](px1-pipe-ring-shrink-rejection-20261010b.001.csv), [px1-pipe-ring-shrink-rejection-20261010b.002.csv](px1-pipe-ring-shrink-rejection-20261010b.002.csv), [px1-pipe-ring-shrink-rejection-20261010b.003.csv](px1-pipe-ring-shrink-rejection-20261010b.003.csv).
