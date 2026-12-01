# proto-gcd-source-bound-20261011

Recorded 2026-10-10 from `results/proto-gcd-source-bound-20261011`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto gcd source bound 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-gcd-source-bound-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-gcd-source-bound-20261011/wk-row.json.gz`: failed_subprogram=gcd
- `proto-gcd-source-bound-20261011/wk-row.json.gz`: own_body_evidence.verdict=rejected
- `proto-gcd-source-bound-20261011/cache-record.json.gz`: row.admitted=false
- `proto-gcd-source-bound-20261011/wk-row.json.gz`: admitted=false
- `proto-gcd-source-bound-20261011/shape-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/gcd-source-bound/shape.cpp:40:54: error: 'getInstList' is a private member of 'llvm::BasicBlock'
- `proto-gcd-source-bound-20261011/shape-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/gcd-source-bound/shape.cpp:84:19: error: use of undeclared identifier 'ConstantFoldTerminator'
- `proto-gcd-source-bound-20261011/shape-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/gcd-source-bound/shape.cpp:84:52: error: use of undeclared identifier 'removeUnreachableBlocks'; did you mean 'EliminateUnreachableBlocks'?

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-gcd-source-bound-20261011.001.csv](proto-gcd-source-bound-20261011.001.csv).
