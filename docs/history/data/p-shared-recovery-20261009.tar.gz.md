# p-shared-recovery-20261009.tar.gz

Recorded 2026-10-10 from `results/p-shared-recovery-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 323,584 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p shared recovery 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-shared-recovery-20261009/identities.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-shared-recovery-20261009/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-shared-recovery-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 111: type/data 1, fixup section .text offset 118=1
- `p-shared-recovery-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 20: type/data 3, fixup section .text offset 192=2
- `p-shared-recovery-20261009/previous-shared-report.json`: functions[3].decode_failure=exception recovery required at offset 12: type/data 3, fixup section .fixup offset 0
- `p-shared-recovery-20261009/previous-shared-report.json`: functions[3].failure=exception recovery required at offset 12: type/data 3, fixup section .fixup offset 0
- `p-shared-recovery-20261009/previous-shared-report.json`: functions[3].status=unavailable

The extract contains 5,455 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 63 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-shared-recovery-20261009.tar.gz.001.csv](p-shared-recovery-20261009.tar.gz.001.csv).
