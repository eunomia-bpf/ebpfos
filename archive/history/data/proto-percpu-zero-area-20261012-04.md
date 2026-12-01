# proto-percpu-zero-area-20261012-04

Recorded 2026-10-10 from `results/proto-percpu-zero-area-20261012-04`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto percpu zero area 20261012 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-percpu-zero-area-20261012-04/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-zero-area-20261012-04/ir-16.log.gz`: !35 = distinct !DICompileUnit(language: DW_LANG_C11, file: !36, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !37, retainedTypes: !1073, globals: !2977, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-zero-area-20261012-04/ir-16.log.gz`: !9050 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9051, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-percpu-zero-area-20261012-04/ir-16.log.gz`: !1006 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-percpu-zero-area-20261012-04/ir-16.log.gz`: !1007 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `proto-percpu-zero-area-20261012-04/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-percpu-zero-area-20261012-04/work/sources/percpu-zero-area-verified-steps/control.cpp", "/workspaces/repository/results/proto-percpu-zero-area-20261012-04/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-percpu-zero-area-20261012-04/work/control"], "rc": 0}
- `proto-percpu-zero-area-20261012-04/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-percpu-zero-area-20261012-04/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-percpu-zero-area-20261012-04/compiled/16-verifier.log.gz`: processed 99755 insns (limit 1000000) max_states_per_insn 28 total_states 10478 peak_states 186 mark_read 0
- `proto-percpu-zero-area-20261012-04/native/kernel.log.gz`: [    0.491175] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-percpu-zero-area-20261012-04/native/kernel.log.gz`: [    0.493692] busybox (71) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 101 regular files and read 64 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-percpu-zero-area-20261012-04/attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-zero-area-20261012-04/measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-zero-area-20261012-04/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-zero-area-20261012-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-zero-area-20261012-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-zero-area-20261012-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-percpu-zero-area-20261012-04.001.csv](proto-percpu-zero-area-20261012-04.001.csv).
