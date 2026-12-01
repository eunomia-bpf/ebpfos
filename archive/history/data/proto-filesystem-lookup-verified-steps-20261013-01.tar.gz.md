# proto-filesystem-lookup-verified-steps-20261013-01.tar.gz

Recorded 2026-10-10 from `results/proto-filesystem-lookup-verified-steps-20261013-01.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/filesystem-lookup-verified-steps/README.md](../../../experiments/proto/archive/loops/filesystem-lookup-verified-steps/README.md):

> Short analysis, measurements,
> comparisons, native controls,
> boundaries, selection, attempt.
> Compressed raw: `results/proto-filesystem-lookup-verified-steps-20261013-01/`.
> Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
> GCC 13.3.0/binutils 2.42, SHA256
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> LLVM 18.1.3/BPF `v3`; this dirty image differs from pristine upstream and
> current WK's image. No verifier/JIT or budget change is made. Canonical
> IR, BTF and image are read in place; expanded derived work is removed.

Recorded command/input/tool observations:

- `proto-filesystem-lookup-verified-steps-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-filesystem-lookup-verified-steps-20261013-01/ir-16.log.gz`: !36 = distinct !DICompileUnit(language: DW_LANG_C11, file: !37, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !38, retainedTypes: !179, globals: !3958, splitDebugInlining: false, nameTableKind: None)
- `proto-filesystem-lookup-verified-steps-20261013-01/ir-16.log.gz`: !3964 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3965, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3966, retainedTypes: !4231, globals: !7622, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-filesystem-lookup-verified-steps-20261013-01/selection-readback.json.gz`: busybox.first_failure=
- `proto-filesystem-lookup-verified-steps-20261013-01/ir-16.log.gz`: !3239 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3232, file: !52, line: 100, baseType: !3240, size: 64, offset: 128)
- `proto-filesystem-lookup-verified-steps-20261013-01/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/1.bc", "-o", "/workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/1.o"], "rc": 0}
- `proto-filesystem-lookup-verified-steps-20261013-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/shape", "/workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/0.bc"], "rc": 0}
- `proto-filesystem-lookup-verified-steps-20261013-01/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/0.o"], "rc": 0}
- `proto-filesystem-lookup-verified-steps-20261013-01/native/kernel.log.gz`: [    1.491936] control (74) used greatest stack depth: 13680 bytes left
- `proto-filesystem-lookup-verified-steps-20261013-01/stack-1.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/1.o"], "rc": 0}
- `proto-filesystem-lookup-verified-steps-20261013-01/stack-1.log.gz`: File: /workspaces/repository/results/proto-filesystem-lookup-verified-steps-20261013-01/work/1.o

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 78 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-filesystem-lookup-verified-steps-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-filesystem-lookup-verified-steps-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-filesystem-lookup-verified-steps-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-filesystem-lookup-verified-steps-20261013-01.tar.gz.001.csv](proto-filesystem-lookup-verified-steps-20261013-01.tar.gz.001.csv).
