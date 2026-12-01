# v-scalar-read-slices-20261015

Recorded 2026-10-10 from `results/v-scalar-read-slices-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/READ-SLICES-BEFORE-CAPTURES-20261015.md](../../../experiments/v-verifier/READ-SLICES-BEFORE-CAPTURES-20261015.md):

> Raw: `results/v-scalar-read-slices-20261015/`, including checked `checks.tar.gz`. Frozen compiler `4bdeb2c4fd`, LLVM18.1.3, unchanged L1 image `351475e5dc93`; admission four CPUs/4GiB, differential four CPUs/1GiB with separate canonical native image `20261006-2d3e88d9f`. Canonical inputs are borrowed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-scalar-read-slices-20261015/verdicts.json.gz`: [0].subprogram_verdicts[0].verdict=rejected
- `v-scalar-read-slices-20261015/verdicts.json.gz`: [0].failed_subprogram=__default_send_IPI_dest_field
- `v-scalar-read-slices-20261015/verdicts.json.gz`: [0].admitted=false
- `v-scalar-read-slices-20261015/verdicts.json.gz`: [0].subprogram_verdicts[0].function=__default_send_IPI_dest_field
- `v-scalar-read-slices-20261015/verdicts.json.gz`: [0].subprogram_verdicts[0].raw_function=__wk_btf_5f5f64656661756c745f73656e645f4950495f646573745f6669656c64
- `v-scalar-read-slices-20261015/first-standalone-scope/verdicts.json.gz`: [133].subprogram_verdicts[0].instruction=32
- `v-scalar-read-slices-20261015/first-standalone-scope/verdicts.json.gz`: [133].failed_subprogram=legitimize_links
- `v-scalar-read-slices-20261015/first-standalone-scope/verdicts.json.gz`: [133].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 371 regular files and read 91 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-scalar-read-slices-20261015.001.csv](v-scalar-read-slices-20261015.001.csv), [v-scalar-read-slices-20261015.002.csv](v-scalar-read-slices-20261015.002.csv), [v-scalar-read-slices-20261015.003.csv](v-scalar-read-slices-20261015.003.csv), [v-scalar-read-slices-20261015.004.csv](v-scalar-read-slices-20261015.004.csv), [v-scalar-read-slices-20261015.005.csv](v-scalar-read-slices-20261015.005.csv), [v-scalar-read-slices-20261015.006.csv](v-scalar-read-slices-20261015.006.csv), [v-scalar-read-slices-20261015.007.csv](v-scalar-read-slices-20261015.007.csv), [v-scalar-read-slices-20261015.008.csv](v-scalar-read-slices-20261015.008.csv), [v-scalar-read-slices-20261015.009.csv](v-scalar-read-slices-20261015.009.csv), [v-scalar-read-slices-20261015.010.csv](v-scalar-read-slices-20261015.010.csv), [v-scalar-read-slices-20261015.011.csv](v-scalar-read-slices-20261015.011.csv), [v-scalar-read-slices-20261015.012.csv](v-scalar-read-slices-20261015.012.csv), [v-scalar-read-slices-20261015.013.csv](v-scalar-read-slices-20261015.013.csv), [v-scalar-read-slices-20261015.014.csv](v-scalar-read-slices-20261015.014.csv), [v-scalar-read-slices-20261015.015.csv](v-scalar-read-slices-20261015.015.csv), [v-scalar-read-slices-20261015.016.csv](v-scalar-read-slices-20261015.016.csv), [v-scalar-read-slices-20261015.017.csv](v-scalar-read-slices-20261015.017.csv).
