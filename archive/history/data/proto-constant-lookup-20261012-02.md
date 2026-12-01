# proto-constant-lookup-20261012-02

Recorded 2026-10-10 from `results/proto-constant-lookup-20261012-02`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/constant-lookup-verified-steps/analysis.md](../../../experiments/proto/archive/loops/constant-lookup-verified-steps/analysis.md):

> `results/proto-constant-lookup-20261012-02/` retains LLVM 18.1.3 builds, derived
> bitcode, objects, frozen C++ sources, unchanged generic cut, transport and all
> commands compressed. Separate KVM guests run original/observation-clone native
> code and admitted compiled code. Both guests use four vCPUs, 1 GiB RAM and the
> existing #63 image identified in the README and command records. This actual
> dirty Linux image is neither pristine upstream nor the current WK L1 image.

Recorded command/input/tool observations:

- `proto-constant-lookup-20261012-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-constant-lookup-20261012-02/ir-16.log.gz`: !37 = distinct !DICompileUnit(language: DW_LANG_C11, file: !38, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !39, retainedTypes: !180, globals: !3959, splitDebugInlining: false, nameTableKind: None)
- `proto-constant-lookup-20261012-02/ir-16.log.gz`: !3965 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3966, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3967, retainedTypes: !4232, globals: !7623, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-constant-lookup-20261012-02/ir-16.log.gz`: !3240 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3233, file: !53, line: 100, baseType: !3241, size: 64, offset: 128)
- `proto-constant-lookup-20261012-02/ir-16.log.gz`: !4122 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-constant-lookup-20261012-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-constant-lookup-20261012-02/work/sources/constant-lookup-verified-steps/control.cpp", "/workspaces/repository/results/proto-constant-lookup-20261012-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-constant-lookup-20261012-02/work/control"], "rc": 0}
- `proto-constant-lookup-20261012-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-constant-lookup-20261012-02/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-constant-lookup-20261012-02/native/kernel.log.gz`: [    1.842091] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-constant-lookup-20261012-02/native/kernel.log.gz`: [    1.847191] busybox (70) used greatest stack depth: 13808 bytes left
- `proto-constant-lookup-20261012-02/native/kernel.log.gz`: [    1.911635] control (74) used greatest stack depth: 13680 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-constant-lookup-20261012-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-constant-lookup-20261012-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-constant-lookup-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-constant-lookup-20261012-02.001.csv](proto-constant-lookup-20261012-02.001.csv).
