# px3-xchg-memory-implicit-lock-20261010-01

Recorded 2026-10-10 from `results/px3-xchg-memory-implicit-lock-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px3 xchg memory implicit lock 20261010 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-xchg-memory-implicit-lock-20261010-01/build.log.gz`: probe.c:89:2: error: function declaration isn’t a prototype [-Werror=strict-prototypes]
- `px3-xchg-memory-implicit-lock-20261010-01/build.log.gz`: /workspaces/repository/results/px3-xchg-memory-implicit-lock-20261010-01/build-wtkvk7dk/source/arch/x86/include/asm/current.h:28:17: error: conflicting types for ‘get_current’; have ‘u64()’ {aka ‘long long unsigned int()’}
- `px3-xchg-memory-implicit-lock-20261010-01/build.log.gz`: probe.c:115:13: error: lvalue required as left operand of assignment
- `px3-xchg-memory-implicit-lock-20261010-01/build.log.gz`: make[2]: *** [/workspaces/repository/results/px3-xchg-memory-implicit-lock-20261010-01/build-wtkvk7dk/source/Makefile:2165: .] Error 2
- `px3-xchg-memory-implicit-lock-20261010-01/build.log.gz`: make[1]: *** [/workspaces/repository/results/px3-xchg-memory-implicit-lock-20261010-01/build-wtkvk7dk/source/Makefile:248: __sub-make] Error 2
- `px3-xchg-memory-implicit-lock-20261010-01/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-xchg-memory-implicit-lock-20261010-01.001.csv](px3-xchg-memory-implicit-lock-20261010-01.001.csv).
