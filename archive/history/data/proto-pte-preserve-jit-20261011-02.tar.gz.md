# proto-pte-preserve-jit-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-pte-preserve-jit-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto pte preserve jit 20261011 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-pte-preserve-jit-20261011-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-pte-preserve-jit-20261011-02/control-build.log.gz`: /workspaces/repository/kernel/tools/include/linux/types.h:33:18: error: type alias redefinition with different types ('uint64_t' (aka 'unsigned long') vs 'unsigned long long')
- `proto-pte-preserve-jit-20261011-02/control-build.log.gz`: /workspaces/repository/experiments/proto/archive/native-abi/pte-preserve-jit/control.cpp:34:3: error: missing field 'object_name' initializer [-Werror,-Wmissing-field-initializers]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-pte-preserve-jit-20261011-02.tar.gz.001.csv](proto-pte-preserve-jit-20261011-02.tar.gz.001.csv).
