# rt-loadavg-group-20261014-02

Recorded 2026-10-10 from `results/rt-loadavg-group-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt loadavg group 20261014 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-loadavg-group-20261014-02/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !179, globals: !527, splitDebugInlining: false, nameTableKind: None)
- `rt-loadavg-group-20261014-02/component2-ir.log.gz`: !557 = distinct !DICompileUnit(language: DW_LANG_C11, file: !558, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-loadavg-group-20261014-02/component2-ir.log.gz`: !560 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-loadavg-group-20261014-02/component2-ir.log.gz`: !818 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !819}
- `rt-loadavg-group-20261014-02/component2-ir.log.gz`: !1580 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1581}
- `rt-loadavg-group-20261014-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-02/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-02/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-02/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-02/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-02/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-loadavg-group-20261014-02/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-group-20261014-02/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-loadavg-group-20261014-02/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-loadavg-group-20261014-02/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-loadavg-group-20261014-02/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-loadavg-group-20261014-02/work/btf-report.json`: type_versions.task_io_accounting[0].btf_id=192
- `rt-loadavg-group-20261014-02/work/btf-report.json`: type_versions.task_io_accounting[0].size=0
- `rt-loadavg-group-20261014-02/work/btf-report.json`: type_versions.task_io_accounting[0].version=962ca6c8eeb10efde3c9c0170586c3ea01a631af96ddafb8e1789fdd61e7a5c9

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 297 regular files and read 105 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-loadavg-group-20261014-02.001.csv](rt-loadavg-group-20261014-02.001.csv), [rt-loadavg-group-20261014-02.002.csv](rt-loadavg-group-20261014-02.002.csv).
