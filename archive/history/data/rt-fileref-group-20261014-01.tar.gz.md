# rt-fileref-group-20261014-01.tar.gz

Recorded 2026-10-10 from `results/rt-fileref-group-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/fileref-group-analysis.md](../../archive/experiments/rt-component-runtime/fileref-group-analysis.md):

> - `results/rt-access-selection-20261014-01/`: deferred VMA access selection;
>   source context/global dependencies, no guest.
> - `results/rt-fileref-selection-20261014-01/`: premature assembly-stage input;
>   file-assembly header refusal, no guest.
> - `results/rt-fileref-selection-20261014-02/`: completed preparation selection,
>   canonical native selection, exact source headers and original old ABI tools.
> - `results/rt-fileref-group-20261014-01/`: extra-endif host failure, no guest.
> - `results/rt-fileref-group-20261014-02/`: host linker error, retained resume
>   script, zero-request wrong-descriptor guest and host export controls.
> - `results/rt-fileref-group-20261014-03/`: final native/compiled guests, compiler
>   records, objects/IR/contracts, BTF reports, host controls and extraction.
> - `results/rt-fileref-regression-20261014-01/`: fresh preceding component pair.

Recorded command/input/tool observations:

- `rt-fileref-group-20261014-01/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !865, globals: !2181, splitDebugInlining: false, nameTableKind: None)
- `rt-fileref-group-20261014-01/manager-ir.log.gz`: !2185 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2186, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2187, retainedTypes: !2188, globals: !3309, splitDebugInlining: false, nameTableKind: None)
- `rt-fileref-group-20261014-01/manager-ir.log.gz`: !3321 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3322, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3323, retainedTypes: !3329, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-fileref-group-20261014-01/entry1-source.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/fileref_component.c:12:2: error: #endif without #if
- `rt-fileref-group-20261014-01/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-fileref-group-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-fileref-group-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-fileref-group-20261014-01/manager-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results
- `rt-fileref-group-20261014-01/manager-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-group-20261014-01/work/runtime-compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-fileref-group-20261014-01/work/manager-types.bc", "-o", "/workspaces/repository/results/rt-fileref-group-20261014-01/work/manager-assembly-requirements.bc"], "rc": 0}
- `rt-fileref-group-20261014-01/failure.log.gz`: RuntimeError: entry1-source: /workspaces/repository/archive/experiments/rt-component-runtime/fileref_component.c:12:2: error: #endif without #if
- `rt-fileref-group-20261014-01/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 118 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-fileref-group-20261014-01.tar.gz.001.csv](rt-fileref-group-20261014-01.tar.gz.001.csv).
