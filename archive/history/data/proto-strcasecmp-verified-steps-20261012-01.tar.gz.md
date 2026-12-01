# proto-strcasecmp-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-strcasecmp-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/strcasecmp-verified-steps/README.md](../../../experiments/proto/archive/loops/strcasecmp-verified-steps/README.md):

> Analysis, measurements, comparisons,
> native observations, classification bytes,
> attempts.
> Compressed raw: `results/proto-strcasecmp-verified-steps-20261012-01/` and
> `-02/`. The first extraction finds WK's prepared module absent; the second
> uses the durable canonical original, explicitly a different input.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-strcasecmp-verified-steps-20261012-01/source-extraction.log.gz`: llvm-extract-18: /workspaces/repository/.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc: error: Could not open input file: No such file or directory
- `proto-strcasecmp-verified-steps-20261012-01/source-extraction.log.gz`: {"argv": ["llvm-extract-18", "--func=strcasecmp", "/workspaces/repository/.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc", "-o", "results/proto-strcasecmp-verified-steps-20261012-01/work/source.bc"], "rc": 1}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-strcasecmp-verified-steps-20261012-01.tar.gz.001.csv](proto-strcasecmp-verified-steps-20261012-01.tar.gz.001.csv).
