# p-xadd-proof-20261009.tar.gz

Recorded 2026-10-10 from `results/p-xadd-proof-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 2,834,432 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p xadd proof 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-xadd-proof-20261009/baseline-mc.json`: failure_forms[0].asm=.byte 0xf3,0x0f,0xa6,0xd0
- `p-xadd-proof-20261009/baseline-mc.json`: failure_forms[0].constraints=={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags}
- `p-xadd-proof-20261009/baseline-mc.json`: failure_forms[0].first_function=sha256_blocks_phe
- `p-xadd-proof-20261009/summary.json`: previously_admitted_enter[3]=internal_container_klist_get
- `p-xadd-proof-20261009/summary.json`: previously_admitted_enter[4]=iput_not_last
- `p-xadd-proof-20261009/summary.json`: previously_admitted_enter[5]=refcount_inc.3570

The extract contains 26,765 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-xadd-proof-20261009.tar.gz.001.csv](p-xadd-proof-20261009.tar.gz.001.csv), [p-xadd-proof-20261009.tar.gz.002.csv](p-xadd-proof-20261009.tar.gz.002.csv), [p-xadd-proof-20261009.tar.gz.003.csv](p-xadd-proof-20261009.tar.gz.003.csv).
