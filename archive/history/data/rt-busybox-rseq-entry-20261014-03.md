# rt-busybox-rseq-entry-20261014-03

Recorded 2026-10-10 from `results/rt-busybox-rseq-entry-20261014-03`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt busybox rseq entry 20261014 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-busybox-rseq-entry-20261014-03/component-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !85, globals: !150, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-rseq-entry-20261014-03/component-ir.log.gz`: !157 = distinct !DICompileUnit(language: DW_LANG_C11, file: !158, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-rseq-entry-20261014-03/component-ir.log.gz`: !160 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-busybox-rseq-entry-20261014-03/component-ir.log.gz`: !606 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !607}
- `rt-busybox-rseq-entry-20261014-03/component-ir.log.gz`: !1368 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1369}
- `rt-busybox-rseq-entry-20261014-03/component-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-busy
- `rt-busybox-rseq-entry-20261014-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-03/work/runtime-compiler/identities.so", "-load-pass-plugi
- `rt-busybox-rseq-entry-20261014-03/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-busybox-rseq-entry-20261014-03/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-busybox-rseq-entry-20261014-03/native/control.log.gz`: libbpf: failed to add legacy kprobe event for '__x64_sys_rseq+0x9': -ENOENT
- `rt-busybox-rseq-entry-20261014-03/native/control.log.gz`: libbpf: prog 'rt_rseq_native_body': failed to create kprobe '__x64_sys_rseq+0x9' perf event: -ENOENT

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 81 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-rseq-entry-20261014-03.001.csv](rt-busybox-rseq-entry-20261014-03.001.csv).
