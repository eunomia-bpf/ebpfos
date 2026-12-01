# rt-resident-switch-20261012-04.tar.gz

Recorded 2026-10-10 from `results/rt-resident-switch-20261012-04.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt resident switch 20261012 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-resident-switch-20261012-04/compiled-diagnostic/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026
- `rt-resident-switch-20261012-04/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `rt-resident-switch-20261012-04/v2-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-resident-switch-20261012-04/compiled-diagnostic/control.log.gz`: libbpf: prog 'rt_switch_worker': BPF program load failed: -EACCES
- `rt-resident-switch-20261012-04/compiled-diagnostic/control.log.gz`: libbpf: prog 'rt_switch_worker': failed to load: -EACCES
- `rt-resident-switch-20261012-04/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-resident-switch-20261012-04/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-resident-switch-20261012-04/work/v2-assembly.bc"], "rc": 0}
- `rt-resident-switch-20261012-04/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-resident-switch-20261012-04/caller-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-resident-switch-20261012-04/work
- `rt-resident-switch-20261012-04/caller-ir.log.gz`: !2190 = !DILocalVariable(name: "error", scope: !2191, file: !2018, line: 17, type: !22)
- `rt-resident-switch-20261012-04/caller-ir.log.gz`: !2342 = !DILocalVariable(name: "error", scope: !2343, file: !2018, line: 17, type: !22)
- `rt-resident-switch-20261012-04/caller-ir.log.gz`: !2462 = !DILocalVariable(name: "error", scope: !2463, file: !2018, line: 17, type: !22)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 166 regular files and read 118 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-resident-switch-20261012-04/compiled-diagnostic/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-resident-switch-20261012-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-resident-switch-20261012-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-resident-switch-20261012-04/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-resident-switch-20261012-04/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-resident-switch-20261012-04/native/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-resident-switch-20261012-04.tar.gz.001.csv](rt-resident-switch-20261012-04.tar.gz.001.csv).
