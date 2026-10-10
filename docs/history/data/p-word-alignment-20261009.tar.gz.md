# p-word-alignment-20261009.tar.gz

Recorded 2026-10-10 from `results/p-word-alignment-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 860,160 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p word alignment 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-word-alignment-20261009/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-word-alignment-20261009/compile.log`: {"baseline": {"id": 443, "function": "__icl_update_topdown_event", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=ADD64mr; instruction or operand lowering required in __icl_update_topdown_event at line 2155262677", "instructions": null, "admitted": false, "verification": "pending", "shared_state_external": true}, "new": {"id": 443, "function": "__icl_update_topdown_event", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=ADD64mr; instruction or operand lowering required in __icl_update_top
- `p-word-alignment-20261009/compile.log`: {"baseline": {"id": 665, "function": "pt_update_head", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=CMPXCHG64rm; instruction or operand lowering required in pt_update_head", "instructions": null, "admitted": false, "verification": "pending", "shared_state_external": true}, "new": {"id": 665, "function": "pt_update_head", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=CMPXCHG64rm; instruction or operand lowering required in pt_update_head", "instructions": null, "admitted": false, "veri
- `p-word-alignment-20261009/compile.log`: {"baseline": {"id": 272, "function": "amd_put_event_constraints", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=CMPXCHG64rm; instruction or operand lowering required in amd_put_event_constraints at line 2157933406", "instructions": null, "admitted": false, "verification": "pending", "shared_state_external": true}, "new": {"id": 272, "function": "amd_put_event_constraints", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=CMPXCHG64rm; instruction or operand lowering required in amd_put_eve
- `p-word-alignment-20261009/new-compile.json`: [34].admitted=false
- `p-word-alignment-20261009/new-compile.json`: [35].admitted=false
- `p-word-alignment-20261009/summary.json`: own_body_admitted=0

The extract contains 3,599 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 394 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-word-alignment-20261009.tar.gz.001.csv](p-word-alignment-20261009.tar.gz.001.csv).
