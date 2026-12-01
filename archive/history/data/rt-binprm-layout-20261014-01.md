# rt-binprm-layout-20261014-01

Recorded 2026-10-10 from `results/rt-binprm-layout-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/binprm-layout-analysis.md](../../archive/experiments/rt-component-runtime/binprm-layout-analysis.md):

> - rt-binprm-layout-20261014-01:
>   generated BTF declarations are included directly and through the layout
>   header, producing duplicate records/enumerators. No KVM. The shared C++
>   header generator now emits `#pragma once`.
> - rt-binprm-layout-20261014-02:
>   nested pointer extent is unknown because the pointer-free planner supplied
>   no ABI. The field-specific host retry identifies `linux_binprm.vma`, size
>   `-1`, in the 408-byte record. No KVM. Actual ELF pointer width repairs the
>   guarded policy without guessing the host width.
> - rt-binprm-layout-20261014-03:
>   all eBPF objects emit, then the C++ controller uses an unqualified
>   `rt_runtime_owner` type hidden by its global variable. No KVM. The explicit
>   `struct` tag repairs compilation; all five emitted executables equal final.
> - rt-binprm-layout-20261014-04:
>   both KVM guests pass every execution check. Reporting then refuses because
>   the schema's default signed `char` differs from the product's unsigned
>   `char` in `linux_binprm.buf`. BTF versions correctly distinguish them; equal
>   sizes/offsets and matching finite execution do not close the type contract.
>   Original report failure/source, schema and contracts remain unchanged.

Recorded command/input/tool observations:

- `rt-binprm-layout-20261014-01/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !875, globals: !2225, splitDebugInlining: false, nameTableKind: None)
- `rt-binprm-layout-20261014-01/manager-ir.log.gz`: !2231 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2232, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2233, retainedTypes: !2301, globals: !2375, splitDebugInlining: false, nameTableKind: None)
- `rt-binprm-layout-20261014-01/manager-ir.log.gz`: !2382 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2383, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2384, retainedTypes: !2385, globals: !3506, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-binprm-layout-20261014-01/entry1-source.log.gz`: /workspaces/repository/results/rt-binprm-layout-20261014-01/work/binprm_types.h:4:8: error: redefinition of 'rlimit'
- `rt-binprm-layout-20261014-01/entry1-source.log.gz`: /workspaces/repository/results/rt-binprm-layout-20261014-01/work/binprm_types.h:17:8: error: redefinition of 'linux_binprm'
- `rt-binprm-layout-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/wor
- `rt-binprm-layout-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-binprm-layout-20261014-01/manager-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-01/work/compi
- `rt-binprm-layout-20261014-01/failure.log.gz`: /workspaces/repository/results/rt-binprm-layout-20261014-01/work/binprm_types.h:62:8: error: redefinition of enumerator 'SOURCE_OFFSET_linux_binprm_interp'
- `rt-binprm-layout-20261014-01/failure.log.gz`: /workspaces/repository/results/rt-binprm-layout-20261014-01/work/binprm_types.h:63:8: error: redefinition of enumerator 'SOURCE_OFFSET_linux_binprm_fdpath'
- `rt-binprm-layout-20261014-01/failure.log.gz`: fatal error: too many errors emitted, stopping now [-ferror-limit=]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 134 regular files and read 73 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-binprm-layout-20261014-01.001.csv](rt-binprm-layout-20261014-01.001.csv).
