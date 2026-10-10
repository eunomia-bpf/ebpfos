# p-core-hubs-20261009.tar.gz

Recorded 2026-10-10 from `results/p-core-hubs-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 2,404,352 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p core hubs 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-core-hubs-20261009/copy_from_kernel_nofault-previous-codegen.log`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/wk-whole-kernel/20261009T091650Z/source-units/11056/types.bc -o /workspaces/repository/.build/wk-whole-kernel/20261009T091650Z/source-units/11056/program.o
- `p-core-hubs-20261009/versions.log`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-core-hubs-20261009/_prb_read_valid-previous-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `p-core-hubs-20261009/copy_from_kernel_nofault-previous-codegen.log`: error: couldn't allocate output register for constraint 'q' at line 2156315724
- `p-core-hubs-20261009/copy_from_kernel_nofault-previous-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/wk-whole-kernel/20261009T091650Z/source-units/11056/types.bc'.
- `p-core-hubs-20261009/references.json`: /workspaces/repository/.build/wk-whole-kernel/20261009T121314Z/loop-counts.so.sha256=e79f5ef1a95ba64c45f82095db1ef1e1d6559cdb837b98838714b6952880c056
- `p-core-hubs-20261009/sized_strscpy-previous-codegen.log`: <inline asm>:1:5: error: invalid register/token name
- `p-core-hubs-20261009/summary.json`: newly_admitted_hubs=0

The extract contains 179 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 444 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-core-hubs-20261009.tar.gz.001.csv](p-core-hubs-20261009.tar.gz.001.csv).
