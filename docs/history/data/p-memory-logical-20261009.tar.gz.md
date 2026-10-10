# p-memory-logical-20261009.tar.gz

Recorded 2026-10-10 from `results/p-memory-logical-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 2,183,168 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p memory logical 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-memory-logical-20261009/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-memory-logical-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 34: type/data 1, fixup section .text offset 150=1
- `p-memory-logical-20261009/affected.json`: [0].admitted=false
- `p-memory-logical-20261009/affected.json`: [1].admitted=false
- `p-memory-logical-20261009/affected.json`: [2].admitted=false
- `p-memory-logical-20261009/scope-configured.log`: {"id": 19581, "function": "alps_set_abs_params_ss4_v2", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=OR8mi; instruction or operand lowering required in alps_set_abs_params_ss4_v2 at line 2148867286", "instructions": null, "admitted": false, "verification": "pending", "shared_state_external": true}
- `p-memory-logical-20261009/scope-configured.log`: {"id": 19585, "function": "alps_set_abs_params_mt_common", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=OR8mi; instruction or operand lowering required in alps_set_abs_params_mt_common", "instructions": null, "admitted": false, "verification": "pending", "shared_state_external": true}
- `p-memory-logical-20261009/scope-summary.json`: reason=No newly compiled image body; family admission measured separately. 126 source functions use LOCK; six use GS owned by U.

The extract contains 7,673 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,469 regular files and read 110 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-memory-logical-20261009.tar.gz.001.csv](p-memory-logical-20261009.tar.gz.001.csv).
