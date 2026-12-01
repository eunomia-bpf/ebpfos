# pp-process-versions-20261016-03

Recorded 2026-10-10 from `results/pp-process-versions-20261016-03`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is pp process versions 20261016 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `pp-process-versions-20261016-03/clang-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `pp-process-versions-20261016-03/module-disassembly.log.gz`: a7c: R_X86_64_PLT32	__stack_chk_fail-0x4
- `pp-process-versions-20261016-03/failure.log.gz`: FileExistsError: [Errno 17] File exists: '/workspaces/repository/.build/pp-process-versions-20261016/compiled-guest/fs'
- `pp-process-versions-20261016-03/deny-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-g", "-O2", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/usr/include/x86_64-linux-gnu", "-DSPLIT_RESULT=-22", "-c", "/workspaces/repository/archive/experiments/pp-process-versions/policy.bpf.c", "-o", "/workspaces/repository/.build/pp-process-versions-20261016/deny.o"], "rc": 0}
- `pp-process-versions-20261016-03/allow-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-g", "-O2", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/usr/include/x86_64-linux-gnu", "-DSPLIT_RESULT=0", "-c", "/workspaces/repository/archive/experiments/pp-process-versions/policy.bpf.c", "-o", "/workspaces/repository/.build/pp-process-versions-20261016/allow.o"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-process-versions-20261016-03.001.csv](pp-process-versions-20261016-03.001.csv).
