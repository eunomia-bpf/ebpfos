# pp-process-versions-20261016-05

Recorded 2026-10-10 from `results/pp-process-versions-20261016-05`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is pp process versions 20261016 05. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `pp-process-versions-20261016-05/native-source.log.gz`: /* all clang versions usable with the kernel support KASAN ABI version 5 */
- `pp-process-versions-20261016-05/native-source.log.gz`: /* Used for emulating ABI behavior of previous Linux versions: */
- `pp-process-versions-20261016-05/native-source.log.gz`: # version here. It is the same as the clang version, and

Observed results (source statements, including failed attempts):

- `pp-process-versions-20261016-05/native-source.log.gz`: echo "error: $< has been modified." >&2; \
- `pp-process-versions-20261016-05/native-source.log.gz`: $(if $(abs_output),,$(error failed to create output directory "$(output)"))
- `pp-process-versions-20261016-05/deny-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-g", "-O2", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/usr/include/x86_64-linux-gnu", "-DSPLIT_RESULT=-22", "-c", "/workspaces/repository/archive/experiments/pp-process-versions/policy.bpf.c", "-o", "/workspaces/repository/.build/pp-process-versions-20261016/deny.o"], "rc": 0}
- `pp-process-versions-20261016-05/native-source.log.gz`: $(error GNU Make >= 4.0 is required. Your Make version is $(MAKE_VERSION))
- `pp-process-versions-20261016-05/compiled/kernel.log.gz`: [    2.062058] busybox (68) used greatest stack depth: 13848 bytes left
- `pp-process-versions-20261016-05/compiled/kernel.log.gz`: [    2.627246] busybox (77) used greatest stack depth: 13808 bytes left
- `pp-process-versions-20261016-05/compiled/kernel.log.gz`: [    2.908342] control (78) used greatest stack depth: 13032 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 44 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-process-versions-20261016-05/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [pp-process-versions-20261016-05.001.csv](pp-process-versions-20261016-05.001.csv), [pp-process-versions-20261016-05.002.csv](pp-process-versions-20261016-05.002.csv), [pp-process-versions-20261016-05.003.csv](pp-process-versions-20261016-05.003.csv).
