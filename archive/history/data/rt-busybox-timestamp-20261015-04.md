# rt-busybox-timestamp-20261015-04

Recorded 2026-10-10 from `results/rt-busybox-timestamp-20261015-04`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt busybox timestamp 20261015 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-busybox-timestamp-20261015-04/component8-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !704, globals: !1533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-timestamp-20261015-04/component8-ir.log.gz`: !1583 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1584, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1585, retainedTypes: !2584, globals: !929, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-timestamp-20261015-04/component8-ir.log.gz`: !10878 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-busybox-timestamp-20261015-04/component8-ir.log.gz`: !7384 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !7374, file: !2091, line: 1334, baseType: !2780, size: 8, offset: 392)
- `rt-busybox-timestamp-20261015-04/component8-ir.log.gz`: !9592 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3109, file: !1604, line: 100, baseType: !9593, size: 64, offset: 128)
- `rt-busybox-timestamp-20261015-04/timestamp2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/timestamp2-idioms.bc", "-o", "/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/timestamp2-assembly.bc"], "rc": 0}
- `rt-busybox-timestamp-20261015-04/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-timestamp-20261015-04/allocator2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-04/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestam
- `rt-busybox-timestamp-20261015-04/native/rt_allocator_after-verifier.log.gz`: processed 4778 insns (limit 1000000) max_states_per_insn 17 total_states 49 peak_states 28 mark_read 0
- `rt-busybox-timestamp-20261015-04/native/timestamp-native-verifier.log.gz`: processed 166 insns (limit 1000000) max_states_per_insn 2 total_states 10 peak_states 10 mark_read 0
- `rt-busybox-timestamp-20261015-04/native/sigabi-native-verifier.log.gz`: processed 23 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 536 regular files and read 412 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-timestamp-20261015-04/native/fault-return-words.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-04/native/tracefs-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-04/native/fault-trials.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-04/native/fault-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-04/native/sigabi-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-04/native/tracefs-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-04/native/fault-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-04/native/sigabi-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

25 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-timestamp-20261015-04.001.csv](rt-busybox-timestamp-20261015-04.001.csv).
