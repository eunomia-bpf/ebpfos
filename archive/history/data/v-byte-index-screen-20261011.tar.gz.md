# v-byte-index-screen-20261011.tar.gz

Recorded 2026-10-10 from `results/v-byte-index-screen-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BYTE-INDEX-SCREEN-20261011.md](../../../experiments/v-verifier/BYTE-INDEX-SCREEN-20261011.md):

> Raw host diagnostics: `results/v-byte-index-screen-20261011/`, compressed
> as `results/v-byte-index-screen-20261011.tar.gz`; `reproduce.py`, compiler
> sources/plugins, derived unit, emitted objects, logs and `summary.json`.
> Canonical IR/BTF/images remain referenced in place. No KVM run or source
> execution occurred. Key data.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-byte-index-screen-20261011/baseline-build.log`: /workspaces/repository/results/v-byte-index-screen-20261011/compiler/fixed_global_array_indices.h:240:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-byte-index-screen-20261011/baseline-build.log`: /workspaces/repository/results/v-byte-index-screen-20261011/compiler/fixed_global_array_indices.h:244:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-byte-index-screen-20261011/baseline-build.log`: /workspaces/repository/results/v-byte-index-screen-20261011/compiler/fixed_global_array_indices.h:393:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-byte-index-screen-20261011/candidate-build.log`: /workspaces/repository/results/v-byte-index-screen-20261011/compiler/fixed_global_array_indices.h:244:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-byte-index-screen-20261011/candidate-build.log`: /workspaces/repository/results/v-byte-index-screen-20261011/compiler/fixed_global_array_indices.h:393:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-byte-index-screen-20261011/context.json`: own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-byte-index-screen-20261011.tar.gz.001.csv](v-byte-index-screen-20261011.tar.gz.001.csv).
