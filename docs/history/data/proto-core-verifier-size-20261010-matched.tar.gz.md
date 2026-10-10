# proto-core-verifier-size-20261010-matched.tar.gz

Recorded 2026-10-10 from `results/proto-core-verifier-size-20261010-matched.tar.gz`. Run date 2026-10-10 (name); lane PROTO; stored allocation 372,736 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/core-verifier-size/README.md](../../../experiments/proto/core-verifier-size/README.md):

> Raw: results/proto-core-verifier-size-20261010-matched/ (rows, boundaries, compiler logs and KVM load evidence). The earlier results/proto-core-verifier-size-20261010/ is an invalid selection attempt. Full cost qualifications and reproduction commands remain in history.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [4].failed_subprogram=null
- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [6].failed_subprogram=null
- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [0].admitted=false
- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [1].admitted=false
- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [2].admitted=false
- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [9].admitted=false
- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [9].failed_subprogram=null
- `proto-core-verifier-size-20261010-matched/rows.json.gz`: [9].own_body_verdict=not_checked

The extract contains 235 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 72 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-core-verifier-size-20261010-matched.tar.gz.001.csv](proto-core-verifier-size-20261010-matched.tar.gz.001.csv).
