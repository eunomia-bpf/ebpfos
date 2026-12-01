# v-nominal-writer-inputs-20261015

Recorded 2026-10-10 from `results/v-nominal-writer-inputs-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NOMINAL-OUTPUT-INPUTS-20261015.md](../../../experiments/v-verifier/NOMINAL-OUTPUT-INPUTS-20261015.md):

> Raw: `results/v-nominal-writer-inputs-20261015/`, `checks.tar.gz`, final
> `verdicts-2.json.gz`, `plan-2.json.gz`, `kvm/2.{serial,tar}.gz`; PoC is guest1.
> Canonical named units were extracted without copying the image/whole IR.
> Both arms use identical `04233cdde` type lowering, source authority and all
> other stages; only the generic load driver changes. Actual borrowed U image
> ELF `5cf80e58dcda`, boot `7a2513ccf1be`; unchanged `215e` checker and budgets.
> Frozen tools, complete sources, commands and hashes are archived. No entry is
> attached or executed, no verifier relaxation, no per-CPU lowering change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-nominal-writer-inputs-20261015/verdicts-2.json.gz`: [0].failed_subprogram=null
- `v-nominal-writer-inputs-20261015/verdicts-2.json.gz`: [1].failed_subprogram=null
- `v-nominal-writer-inputs-20261015/archive-files.json.gz`: wk-tools/loop-counts.so.bytes=902104
- `v-nominal-writer-inputs-20261015/archive-files.json.gz`: wk-tools/loop-counts.so.sha256=68f3954503e30eca055655a402e54193ed5757b3b3fb6369ce8ea4faee63603d
- `v-nominal-writer-inputs-20261015/archive-files.json.gz`: driver-candidate-source/tools/componentizer/btf_container_pass.cpp.bytes=9935
- `v-nominal-writer-inputs-20261015/verdicts-1.json.gz`: [15].admitted=false
- `v-nominal-writer-inputs-20261015/verdicts-1.json.gz`: [15].failed_subprogram=null
- `v-nominal-writer-inputs-20261015/verdicts-1.json.gz`: [15].own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 282 regular files and read 143 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-nominal-writer-inputs-20261015.001.csv](v-nominal-writer-inputs-20261015.001.csv), [v-nominal-writer-inputs-20261015.002.csv](v-nominal-writer-inputs-20261015.002.csv), [v-nominal-writer-inputs-20261015.003.csv](v-nominal-writer-inputs-20261015.003.csv), [v-nominal-writer-inputs-20261015.004.csv](v-nominal-writer-inputs-20261015.004.csv), [v-nominal-writer-inputs-20261015.005.csv](v-nominal-writer-inputs-20261015.005.csv).
