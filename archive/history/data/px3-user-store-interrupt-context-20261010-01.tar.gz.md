# px3-user-store-interrupt-context-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-user-store-interrupt-context-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/user-store-interrupt-context/README.md](../../../experiments/proto/archive/native-abi/user-store-interrupt-context/README.md):

> - `results/px3-user-store-interrupt-context-20261010-01/`: native build rejects
>   the unsuffixed tracepoint call; no guest or BPF admission. Compressed build
>   log, command and one CSV error row. Known naming trap.
> - `results/px3-user-store-interrupt-context-20261010-02/`: corrected module
>   and BPF source compile, but C++ global `link` collides with POSIX `link` from
>   `unistd.h`. No guest or BPF admission. Build log, commands, BPF IR/disassembly
>   and one error row survive; temporary binaries were not retained in this
>   failed attempt. New toolchain lesson.
> - `results/px3-user-store-interrupt-context-20261010-03/`: passing separate
>   KVM guests; compressed build/console/kernel/verifier logs, module,
>   controller, BPF object/IR/disassembly and native disassembly, about 2.5 MB.
>   The runner now archives module/BPF outputs immediately after their builds.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-user-store-interrupt-context-20261010-01/build.log.gz`: probe.c:30:19: error: implicit declaration of function ‘trace_px3_user_store_context’; did you mean ‘trace_px3_user_store_context_tp’? [-Werror=implicit-function-declaration]
- `px3-user-store-interrupt-context-20261010-01/build.log.gz`: make[3]: *** [/workspaces/repository/kernel/scripts/Makefile.build:289: probe.o] Error 1
- `px3-user-store-interrupt-context-20261010-01/build.log.gz`: make[2]: *** [/workspaces/repository/kernel/Makefile:2165: .] Error 2
- `px3-user-store-interrupt-context-20261010-01/build.log.gz`: make[1]: *** [/workspaces/repository/kernel/Makefile:248: __sub-make] Error 2
- `px3-user-store-interrupt-context-20261010-01/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-user-store-interrupt-context-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-user-store-interrupt-context-20261010-01.tar.gz.001.csv](px3-user-store-interrupt-context-20261010-01.tar.gz.001.csv).
