# v-typed-writer-contracts-20261015

Recorded 2026-10-10 from `results/v-typed-writer-contracts-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/TYPED-WRITER-CONTRACTS-20261015.md](../../../experiments/v-verifier/TYPED-WRITER-CONTRACTS-20261015.md):

> Raw: `results/v-typed-writer-contracts-20261015/`, `kvm/2.serial.gz`, `kvm/2.tar.gz`, `source-driven-kvm-verdicts.json.gz`, `function-costs.json.gz`, frozen `checks.tar.gz`. Compiler pair usesc0d8e15e0 plus only the two owned implementation changes; other stages reproduce WK43aef470 and borrow matching tools. The first78-load diagnostic (`kvm/1.*`) creates the driver after lowering and masks two entry stops; it supplies no acceptance delta. Selected extracted inputs are recovered before WK retires its scratch tree; canonical IR/BTF/images are read in place. Final lowered `units/*.bc` are not early inference inputs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-typed-writer-contracts-20261015/kvm-verdicts.json.gz`: [0].failed_subprogram=null
- `v-typed-writer-contracts-20261015/kvm-verdicts.json.gz`: [1].failed_subprogram=null
- `v-typed-writer-contracts-20261015/kvm-verdicts.json.gz`: [0].admitted=false
- `v-typed-writer-contracts-20261015/kvm-verdicts.json.gz`: [0].own_body_verdict=not_checked
- `v-typed-writer-contracts-20261015/source-driven-kvm-verdicts.json.gz`: [77].admitted=false
- `v-typed-writer-contracts-20261015/source-driven-kvm-verdicts.json.gz`: [77].failed_subprogram=null
- `v-typed-writer-contracts-20261015/source-driven-kvm-verdicts.json.gz`: [77].own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 175 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-typed-writer-contracts-20261015.tar.gz.001.csv](v-typed-writer-contracts-20261015.tar.gz.001.csv), [v-typed-writer-contracts-20261015.tar.gz.002.csv](v-typed-writer-contracts-20261015.tar.gz.002.csv), [v-typed-writer-contracts-20261015.tar.gz.003.csv](v-typed-writer-contracts-20261015.tar.gz.003.csv), [v-typed-writer-contracts-20261015.004.csv](v-typed-writer-contracts-20261015.004.csv).
