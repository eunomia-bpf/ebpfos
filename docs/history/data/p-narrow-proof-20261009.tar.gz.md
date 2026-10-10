# p-narrow-proof-20261009.tar.gz

Recorded 2026-10-10 from `results/p-narrow-proof-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 6,021,120 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p narrow proof 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-narrow-proof-20261009/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-narrow-proof-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 34: type/data 1, fixup section .text offset 150=1
- `p-narrow-proof-20261009/affected.json`: [0].admitted=false
- `p-narrow-proof-20261009/affected.json`: [1].admitted=false
- `p-narrow-proof-20261009/affected.json`: [2].admitted=false
- `p-narrow-proof-20261009/summary.json`: next_failure[7].message=error: unlowered x86 assembly: opcode=CMPXCHG16B; instruction or operand lowering required in refill_sheaf
- `p-narrow-proof-20261009/units-build.log`: tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-narrow-proof-20261009/units-build.log`: 1 error generated.

The extract contains 9,960 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,055 regular files and read 74 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-narrow-proof-20261009.tar.gz.001.csv](p-narrow-proof-20261009.tar.gz.001.csv), [p-narrow-proof-20261009.tar.gz.002.csv](p-narrow-proof-20261009.tar.gz.002.csv).
