# proto-ktime-expiry-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-ktime-expiry-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto ktime expiry 20261012 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-ktime-expiry-20261012-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-ktime-expiry-20261012-02/ir-16.log.gz`: !47 = distinct !DICompileUnit(language: DW_LANG_C11, file: !48, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !49, retainedTypes: !191, globals: !3964, splitDebugInlining: false, nameTableKind: None)
- `proto-ktime-expiry-20261012-02/ir-16.log.gz`: !3970 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3971, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3972, retainedTypes: !4237, globals: !7628, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-ktime-expiry-20261012-02/ir-16.log.gz`: !3245 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3238, file: !63, line: 100, baseType: !3246, size: 64, offset: 128)
- `proto-ktime-expiry-20261012-02/ir-16.log.gz`: !4127 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-ktime-expiry-20261012-02/coverage.csv.gz`: numeric.original_stable_calls.count=8
- `proto-ktime-expiry-20261012-02/assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-ktime-expiry-20261012-02/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-ktime-expiry-20261012-02/work/source.bc", "-o", "/workspaces/repository/results/proto-ktime-expiry-20261012-02/work/lowered.bc"], "rc": 0}
- `proto-ktime-expiry-20261012-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-ktime-expiry-20261012-02/work/sources/ktime-expiry-verified-steps/control.cpp", "/workspaces/repository/results/proto-ktime-expiry-20261012-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-ktime-expiry-20261012-02/work/control"], "rc": 0}
- `proto-ktime-expiry-20261012-02/analysis.md.gz`: schedule state match native at completion. Early mismatch has only one ID
- `proto-ktime-expiry-20261012-02/analysis.md.gz`: read; inside-retry mismatch exits without reading sample fields or validating
- `proto-ktime-expiry-20261012-02/analysis.md.gz`: its matching sequence check. Done and invalid-phase controls preserve the

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 95 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-ktime-expiry-20261012-02/attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ktime-expiry-20261012-02/measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ktime-expiry-20261012-02/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ktime-expiry-20261012-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ktime-expiry-20261012-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ktime-expiry-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-ktime-expiry-20261012-02.tar.gz.001.csv](proto-ktime-expiry-20261012-02.tar.gz.001.csv).
