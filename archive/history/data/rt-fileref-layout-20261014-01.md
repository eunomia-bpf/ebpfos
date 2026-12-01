# rt-fileref-layout-20261014-01

Recorded 2026-10-10 from `results/rt-fileref-layout-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/fileref-layout-analysis.md](../../archive/experiments/rt-component-runtime/fileref-layout-analysis.md):

> - `results/rt-fileref-layout-20261014-01/`: host ELF contract refusal because
>   the component's shared hold definition was missing. No guest ran.
> - `results/rt-fileref-layout-20261014-02/`: first passing native/compiled pair,
>   complete state/migration/refusal histories and independent alias observer.
> - `results/rt-fileref-layout-20261014-03/`: final pair, also recording that the
>   deliberately stale aliases normalize equal; all prior eBPF executable
>   sections and complete histories remain unchanged.
> - `results/rt-fileref-layout-regression-20261014-01/`: fresh code-only pair.

Recorded command/input/tool observations:

- `rt-fileref-layout-20261014-01/component1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !145, globals: !410, splitDebugInlining: false, nameTableKind: None)
- `rt-fileref-layout-20261014-01/component1-ir.log.gz`: !431 = distinct !DICompileUnit(language: DW_LANG_C11, file: !432, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-fileref-layout-20261014-01/component1-ir.log.gz`: !433 = distinct !DICompileUnit(language: DW_LANG_C11, file: !434, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-fileref-layout-20261014-01/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-fileref-layout-20261014-01/open-selection.json.gz`: [1].failed_subprogram=null
- `rt-fileref-layout-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-layout-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-layout-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-layout-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-layout-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-layout-20261014-01/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/reposi
- `rt-fileref-layout-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-layout-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-fileref-layout-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-fileref-layout-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-fileref-layout-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-fileref-layout-20261014-01/closure1-types.log.gz`: void_result_abi v1___file_ref_put_badval
- `rt-fileref-layout-20261014-01/failure.log.gz`: RuntimeError: contract1: libbpf: failed to find BTF for extern 'rt_fileref_hold' [222] section: -2
- `rt-fileref-layout-20261014-01/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-fileref-layout-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-fileref-layout-20261014-01/work/context1.bc", "-o", "/workspaces/repository/results/rt-fileref-layout-20261014-01/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 178 regular files and read 102 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-fileref-layout-20261014-01/bindings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-fileref-layout-20261014-01.001.csv](rt-fileref-layout-20261014-01.001.csv).
