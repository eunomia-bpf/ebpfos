# v-typed-memory-regressions-20261015

Recorded 2026-10-10 from `results/v-typed-memory-regressions-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/TYPED-MEMORY-REGRESSIONS-20261015.md](../../../experiments/v-verifier/TYPED-MEMORY-REGRESSIONS-20261015.md):

> Raw `results/v-typed-memory-regressions-20261015/`:14 PoC and24 final paired
> KVM loads cover all7 current invalid-argument cases plus the other5 V losses.
> Nine of12 inputs exactly match WK; three are labelled reconstructions from
> selected prepared originals. Both arms share each source and actual boot
> 5b663475275d /native image BTF, unchanged budgets, common landed type lowering
> and source authority. The CSV retains per-root inserted-check counts;
> runtime cost is unmeasured. The first host attempt used an old loop plugin
> without the requested checked-backedge pass; it receives no KVM credit.
> All failed attempts, frozen tools, selected inputs and logs are compressed.
> Canonical IR/BTF/images were read in place. No whole-image/module batch,
> native registration or verifier change; WK owns the next acceptance run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-typed-memory-regressions-20261015/verdicts-2.json.gz`: [0].failed_subprogram=null
- `v-typed-memory-regressions-20261015/verdicts-2.json.gz`: [1].failed_subprogram=null
- `v-typed-memory-regressions-20261015/verdicts-2.json.gz`: [0].admitted=true
- `v-typed-memory-regressions-20261015/verdicts-2.json.gz`: [0].subprogram_verdicts[0].function=fpstate_reset
- `v-typed-memory-regressions-20261015/verdicts-2.json.gz`: [0].subprogram_verdicts[0].raw_function=__wk_btf_667073746174655f7265736574
- `v-typed-memory-regressions-20261015/verdicts-1.json.gz`: [13].admitted=false
- `v-typed-memory-regressions-20261015/verdicts-1.json.gz`: [13].failed_subprogram=null
- `v-typed-memory-regressions-20261015/verdicts-1.json.gz`: [13].own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 65 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-typed-memory-regressions-20261015.001.csv](v-typed-memory-regressions-20261015.001.csv).
