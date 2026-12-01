# proto-idle-deepest-20261013-01

Recorded 2026-10-10 from `results/proto-idle-deepest-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/idle-deepest-verified-steps/analysis.md](../../../experiments/proto/archive/loops/idle-deepest-verified-steps/analysis.md):

> `results/proto-idle-deepest-20261013-01/` retains frozen sources, unchanged cut,
> LLVM 18.1.3 builds, derived IR/objects, commands and compressed KVM output.
> Separate native and compiled guests use four vCPUs, 1 GiB RAM and the existing
> #63 dirty Linux image identified in the README and guest command records.
> This is neither pristine upstream nor WK's current L1 image; verifier/JIT and
> budgets are unchanged. No native code supplies a compiled operation.

Recorded command/input/tool observations:

- `proto-idle-deepest-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-idle-deepest-20261013-01/ir-16.log.gz`: !35 = distinct !DICompileUnit(language: DW_LANG_C11, file: !36, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !37, retainedTypes: !178, globals: !3957, splitDebugInlining: false, nameTableKind: None)
- `proto-idle-deepest-20261013-01/ir-16.log.gz`: !3963 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3964, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3965, retainedTypes: !4230, globals: !7621, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-idle-deepest-20261013-01/ir-16.log.gz`: !3238 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3231, file: !51, line: 100, baseType: !3239, size: 64, offset: 128)
- `proto-idle-deepest-20261013-01/ir-16.log.gz`: !4120 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-idle-deepest-20261013-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-idle-deepest-20261013-01/work/sources/idle-deepest-verified-steps/control.cpp", "/workspaces/repository/results/proto-idle-deepest-20261013-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-idle-deepest-20261013-01/work/control"], "rc": 0}
- `proto-idle-deepest-20261013-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-idle-deepest-20261013-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-idle-deepest-20261013-01/native/kernel.log.gz`: [    2.881011] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-idle-deepest-20261013-01/native/kernel.log.gz`: [    2.896754] busybox (73) used greatest stack depth: 13808 bytes left
- `proto-idle-deepest-20261013-01/native/kernel.log.gz`: [    2.920201] control (75) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-idle-deepest-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-idle-deepest-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-idle-deepest-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-idle-deepest-20261013-01.001.csv](proto-idle-deepest-20261013-01.001.csv).
