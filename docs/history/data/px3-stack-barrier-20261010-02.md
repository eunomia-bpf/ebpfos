# px3-stack-barrier-20261010-02

Recorded 2026-10-10 from `results/px3-stack-barrier-20261010-02`. Run date 2026-10-10 (name); lane PX3; stored allocation 12,288 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 stack barrier 20261010 02. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-stack-barrier-20261010-02/build.log.gz`: probe.c:27:23: error: expected ‘)’ before ‘__attribute__’
- `px3-stack-barrier-20261010-02/build.log.gz`: probe.c:27:41: error: expected identifier or ‘(’ before ‘)’ token
- `px3-stack-barrier-20261010-02/build.log.gz`: probe.c:53:50: error: implicit declaration of function ‘native_long’; did you mean ‘native_short’? [-Werror=implicit-function-declaration]
- `px3-stack-barrier-20261010-02/build.log.gz`: make[2]: *** [/workspaces/repository/kernel/Makefile:2165: .] Error 2
- `px3-stack-barrier-20261010-02/build.log.gz`: make[1]: *** [/workspaces/repository/kernel/Makefile:248: __sub-make] Error 2
- `px3-stack-barrier-20261010-02/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-stack-barrier-20261010-02.001.csv](px3-stack-barrier-20261010-02.001.csv).
