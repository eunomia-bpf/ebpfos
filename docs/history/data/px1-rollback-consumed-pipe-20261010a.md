# px1-rollback-consumed-pipe-20261010a

Recorded 2026-10-10 from `results/px1-rollback-consumed-pipe-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/rollback-consumed-pipe/README.md](../../../experiments/proto/rollback-consumed-pipe/README.md):

> **Raw paths.** `results/px1-rollback-consumed-pipe-20261010a/` retains a failed
> client build and its source, 3,112 compressed bytes; no guest ran in that
> attempt. `results/px1-rollback-consumed-pipe-20261010b/` retains the passing
> build/KVM output, 20,674 compressed bytes. The adjacent 22,761-byte CSV includes
> all cases, verdicts, totals, the build failure and one exact serial reassembly.
> Raw is retained. No whole-image batch ran.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px1-rollback-consumed-pipe-20261010a/build.log.gz`: /usr/include/x86_64-linux-gnu/bits/unistd.h:28:10: error: ‘ssize_t __read_alias(int, void*, size_t)’ writing 64 or more bytes into a region of size 32 overflows the destination [-Werror=stringop-overflow=]
- `px1-rollback-consumed-pipe-20261010a/build.log.gz`: 23 | struct Report { int64_t bytes, error, begin_ns, end_ns; char data[32]; };

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-rollback-consumed-pipe-20261010a.001.csv](px1-rollback-consumed-pipe-20261010a.001.csv).
