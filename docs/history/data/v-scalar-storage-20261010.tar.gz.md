# v-scalar-storage-20261010.tar.gz

Recorded 2026-10-10 from `results/v-scalar-storage-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SCALAR-STORAGE-BOUNDS-20261010.md](../../../experiments/v-verifier/SCALAR-STORAGE-BOUNDS-20261010.md):

> Raw `results/v-scalar-storage-20261010/`, compressed as
> `results/v-scalar-storage-20261010.tar.gz`, retains compiler binaries, derived
> units, objects, commands and guest logs. It includes corrected host fixture
> errors and an incorrect image filename that stopped QEMU before Linux boot.
> Canonical IR/BTF/images were referenced in place. Only these three touched
> functions received scoped checks; WK alone measures whole-image admission.
> Key CSV,
> effective inputs and paired results.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-scalar-storage-20261010/host-new/lower.log`: opt-18: results/v-scalar-storage-20261010/host-new/source.ll:102:12: error: invalid cast opcode for cast from 'i64' to 'i64'
- `v-scalar-storage-20261010/wk-rows.json`: [0].failed_subprogram=test_taint
- `v-scalar-storage-20261010/host-existing/summary.json`: bounded_loop_counts=6
- `v-scalar-storage-20261010/host-existing/summary.json`: implicit_and_early_exit_counts_unchanged=true
- `v-scalar-storage-20261010/wk-rows.json`: [2].verdict_cache_origin.load_id=20235
- `v-scalar-storage-20261010/wk-rows.json`: [2].verdict_cache_origin.run=/workspaces/repository/results/wk-20261009T212020Z
- `v-scalar-storage-20261010/wk-rows.json`: [2].verdict_cached=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 219 regular files and read 97 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-scalar-storage-20261010.tar.gz.001.csv](v-scalar-storage-20261010.tar.gz.001.csv).
