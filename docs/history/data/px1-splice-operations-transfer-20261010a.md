# px1-splice-operations-transfer-20261010a

Recorded 2026-10-10 from `results/px1-splice-operations-transfer-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/splice-operations-transfer/README.md](../../../experiments/proto/splice-operations-transfer/README.md):

> **Evidence.** Analysis, key data,
> transfer lesson and
> updated build-warning lesson.
> Raw: `results/px1-splice-operations-transfer-20261010a/` (failed client build,
> three compressed files, 3,708 bytes) and
> `results/px1-splice-operations-transfer-20261010b/` (72-case KVM run, five
> compressed files, 51,751 bytes), both retained. The adjacent CSV has 77
> records, 79,418 bytes, including the build failure and one console insertion.
> The second build, first guest execution and first extraction passed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px1-splice-operations-transfer-20261010a/build.log.gz`: /workspaces/repository/experiments/proto/splice-operations-transfer/client.cpp:49:3: error: this ‘if’ clause does not guard... [-Werror=misleading-indentation]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 10.

Table format revision: 2.

CSV extracts: [px1-splice-operations-transfer-20261010a.001.csv](px1-splice-operations-transfer-20261010a.001.csv).
