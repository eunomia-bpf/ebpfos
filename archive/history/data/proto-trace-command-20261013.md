# proto-trace-command-20261013

Recorded 2026-10-10 from `results/proto-trace-command-20261013`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto trace command 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-trace-command-20261013/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-trace-command-20261013/ir-16.log.gz`: !36 = distinct !DICompileUnit(language: DW_LANG_C11, file: !37, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !38, retainedTypes: !179, globals: !3958, splitDebugInlining: false, nameTableKind: None)
- `proto-trace-command-20261013/ir-16.log.gz`: !3964 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3965, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3966, retainedTypes: !4231, globals: !7622, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-trace-command-20261013/ir-16.log.gz`: !3239 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3232, file: !52, line: 100, baseType: !3240, size: 64, offset: 128)
- `proto-trace-command-20261013/ir-16.log.gz`: !4121 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-trace-command-20261013/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-trace-command-20261013/work/sources/trace-command-verified-steps/control.cpp", "/workspaces/repository/results/proto-trace-command-20261013/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-trace-command-20261013/work/control"], "rc": 0}
- `proto-trace-command-20261013/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-trace-command-20261013/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-trace-command-20261013/native/kernel.log.gz`: [    1.621427] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-trace-command-20261013/native/kernel.log.gz`: [    1.641027] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-trace-command-20261013/native/kernel.log.gz`: [    1.646296] busybox (70) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 75 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-trace-command-20261013/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-command-20261013/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-command-20261013/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-trace-command-20261013.001.csv](proto-trace-command-20261013.001.csv).
