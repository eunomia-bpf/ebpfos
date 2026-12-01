# v-optional-object-inputs-20261015

Recorded 2026-10-10 from `results/v-optional-object-inputs-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/OPTIONAL-NOMINAL-INPUTS-20261015.md](../../../experiments/v-verifier/OPTIONAL-NOMINAL-INPUTS-20261015.md):

> Raw `results/v-optional-object-inputs-20261015/`: guests1/2, plans/verdicts,
> per-object authority, checked archive with sources/tools/commands. ELF
> c46e44a960b1, boot88c947901ce9; unchanged215e checker/budgets. No per-CPU,
> kernel or KOperation change. WK acceptance and common in-place execution
> remain pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-optional-object-inputs-20261015/verdicts-2.json.gz`: [0].failed_subprogram=null
- `v-optional-object-inputs-20261015/verdicts-2.json.gz`: [1].failed_subprogram=null
- `v-optional-object-inputs-20261015/summary.json.gz`: admitted=0
- `v-optional-object-inputs-20261015/identity.json.gz`: summary.admitted=0
- `v-optional-object-inputs-20261015/verdicts-2.json.gz`: [0].admitted=false
- `v-optional-object-inputs-20261015/verdicts-1.json.gz`: [15].subprogram_verdicts[0].instruction=26
- `v-optional-object-inputs-20261015/verdicts-1.json.gz`: [15].failed_subprogram=sugov_should_update_freq
- `v-optional-object-inputs-20261015/verdicts-1.json.gz`: [15].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 154 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-optional-object-inputs-20261015.001.csv](v-optional-object-inputs-20261015.001.csv).
