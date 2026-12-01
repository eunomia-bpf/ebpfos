# v-forwarded-optional-object-inputs-20261015

Recorded 2026-10-10 from `results/v-forwarded-optional-object-inputs-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/FORWARDED-OPTIONAL-INPUTS-20261015.md](../../../experiments/v-verifier/FORWARDED-OPTIONAL-INPUTS-20261015.md):

> Raw `results/v-forwarded-optional-object-inputs-20261015/`:paired plans/verdicts,
> per-object authority, compressed KVM triplets and checked build archive.
> Inputs reuse the preceding V worklist:15 exact WK084851 inputs and19 selected
> WK093420 reconstructions; each pair shares source/tools/authority and actual
> ELF c46e44a960b1 /boot88c947901ce9, with unchanged verifier budgets. No body
> executes. WK acceptance and common in-place execution remain pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-forwarded-optional-object-inputs-20261015/verdicts-2.json.gz`: [0].failed_subprogram=null
- `v-forwarded-optional-object-inputs-20261015/verdicts-2.json.gz`: [1].failed_subprogram=null
- `v-forwarded-optional-object-inputs-20261015/verdicts-2.json.gz`: [0].admitted=false
- `v-forwarded-optional-object-inputs-20261015/verdicts-2.json.gz`: [0].own_body_verdict=not_checked
- `v-forwarded-optional-object-inputs-20261015/verdicts-1.json.gz`: [11].admitted=false
- `v-forwarded-optional-object-inputs-20261015/verdicts-1.json.gz`: [11].failed_subprogram=null
- `v-forwarded-optional-object-inputs-20261015/verdicts-1.json.gz`: [11].own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 154 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-forwarded-optional-object-inputs-20261015.001.csv](v-forwarded-optional-object-inputs-20261015.001.csv).
