# proto-core-verifier-loop-cuts-20261010.tar.gz

Recorded 2026-10-10 from `results/proto-core-verifier-loop-cuts-20261010.tar.gz`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/core-verifier-loop-cuts/README.md](../../../experiments/proto/archive/loops/core-verifier-loop-cuts/README.md):

> **Analysis and raw:** This README and analysis.md analyze
> `results/proto-core-verifier-loop-cuts-20261010/`. Nine adjacent CSVs retain
> the key data, together 35,941 bytes. Compiler inputs/outputs, stock logs,
> KVM serial streams and generated work are compressed there. Raw remains
> until publication; no canonical IR/BTF/image copy, product edit or
> whole-image compilation batch. The timing series is closed. The next
> maintainer question is the canonical list/tree writer and construction
> invariant study.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-core-verifier-loop-cuts-20261010/wk-counts.json.gz`: [0].own_body_verdict=rejected
- `proto-core-verifier-loop-cuts-20261010/wk-counts.json.gz`: [2].own_body_verdict=rejected
- `proto-core-verifier-loop-cuts-20261010/wk-counts.json.gz`: [0].count=161
- `proto-core-verifier-loop-cuts-20261010/wk-counts.json.gz`: [1].own_body_verdict=not_checked
- `proto-core-verifier-loop-cuts-20261010/wk-core-failures.json.gz`: [37].verdict_cache_origin.archive=31.tar.gz
- `proto-core-verifier-loop-cuts-20261010/wk-core-failures.json.gz`: [37].verdict_cache_origin.load_id=20880
- `proto-core-verifier-loop-cuts-20261010/wk-core-failures.json.gz`: [37].verdict_cache_origin.run=/workspaces/repository/results/wk-20261010T073245Z

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 222 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-core-verifier-loop-cuts-20261010.tar.gz.001.csv](proto-core-verifier-loop-cuts-20261010.tar.gz.001.csv).
