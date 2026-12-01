# proto-llist-add-20261014-04

Recorded 2026-10-10 from `results/proto-llist-add-20261014-04`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto llist add 20261014 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-llist-add-20261014-04/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-llist-add-20261014-04/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !11, splitDebugInlining: false, nameTableKind: None)
- `proto-llist-add-20261014-04/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-llist-add-20261014-04/selection.json.gz`: per_function.failure_cause=verifier_limit: The sequence of # jumps is too complex.
- `proto-llist-add-20261014-04/selection.json.gz`: per_function.failure_owner=U
- `proto-llist-add-20261014-04/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-llist-add-20261014-04/work/sources/llist-add-verified-steps/control.cpp", "/workspaces/repository/results/proto-llist-add-20261014-04/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-llist-add-20261014-04/work/control"], "rc": 0}
- `proto-llist-add-20261014-04/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-llist-add-20261014-04/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-llist-add-20261014-04/native/kernel.log.gz`: [    1.967542] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-llist-add-20261014-04/native/kernel.log.gz`: [    1.994228] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-llist-add-20261014-04/native/kernel.log.gz`: [    3.105911] control (73) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 87 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-llist-add-20261014-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-llist-add-20261014-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-llist-add-20261014-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-llist-add-20261014-04.001.csv](proto-llist-add-20261014-04.001.csv).
