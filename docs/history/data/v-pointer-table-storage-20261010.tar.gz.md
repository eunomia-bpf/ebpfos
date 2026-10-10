# v-pointer-table-storage-20261010.tar.gz

Recorded 2026-10-10 from `results/v-pointer-table-storage-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/POINTER-TABLE-STORAGE-20261010.md](../../../experiments/v-verifier/POINTER-TABLE-STORAGE-20261010.md):

> Raw `results/v-pointer-table-storage-20261010/`, compressed as
> `results/v-pointer-table-storage-20261010.tar.gz`, retains commands, compiler
> artifacts, units, binaries and logs, including fixture/extraction mistakes.
> WK cleanup removed the compiler after both guests completed; the final hash
> read failed. Comparison was recovered from complete logs and the retained
> plugin, without rerunning guests; the runner now reads that hash earlier.
> Canonical assets remain referenced in place.
> Key CSV,
> paired effective inputs/results.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-pointer-table-storage-20261010/155611-summary.json.gz`: statuses.libbpf_failure=9507
- `v-pointer-table-storage-20261010/155611-summary.json.gz`: statuses.verifier_failure=1080
- `v-pointer-table-storage-20261010/155611-function-delta.json.gz`: gradients.admitted.net=5
- `v-pointer-table-storage-20261010/155611-function-delta.json.gz`: gradients.admitted.gained[0]=early_memblock
- `v-pointer-table-storage-20261010/155611-function-delta.json.gz`: gradients.admitted.gained[1]=err_pos
- `v-pointer-table-storage-20261010/wk-rows.json`: [6].verdict_cache_origin.load_id=20936
- `v-pointer-table-storage-20261010/wk-rows.json`: [6].verdict_cache_origin.run=/workspaces/repository/results/wk-20261010T035509Z
- `v-pointer-table-storage-20261010/wk-rows.json`: [6].verdict_cached=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 270 regular files and read 129 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-pointer-table-storage-20261010.tar.gz.001.csv](v-pointer-table-storage-20261010.tar.gz.001.csv).
