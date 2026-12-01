# rt-busybox-timestamp-20261015-03

Recorded 2026-10-10 from `results/rt-busybox-timestamp-20261015-03`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/scheduled-state-coverage.md](../../../docs/lessons/scheduled-state-coverage.md):

> The October 15 timestamp runtime step/CSVs exposes a structural engagement miss. Both original normalization roots admit, but run03 cannot observe the intended held call from a tmpfs timestamp update. Tmpfs declares FS_MGTIME and takes the multi-grained setter path; the selected normalizer is bypassed there. The controller uses ramfs for the held update and BusyBox timestamp workload, retaining the original Linux setter and checking its actual entry rather than extending a timeout or inventing a private call. The admitted-but-incomplete run remains under `results/rt-busybox-timestamp-20261015-03/`; it establishes neither a timestamp switch nor a general quiescence failure.

Recorded command/input/tool observations:

- `rt-busybox-timestamp-20261015-03/component8-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !704, globals: !1533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-timestamp-20261015-03/component8-ir.log.gz`: !1583 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1584, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1585, retainedTypes: !2584, globals: !929, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-timestamp-20261015-03/component8-ir.log.gz`: !10878 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-busybox-timestamp-20261015-03/component8-ir.log.gz`: !7384 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !7374, file: !2091, line: 1334, baseType: !2780, size: 8, offset: 392)
- `rt-busybox-timestamp-20261015-03/component8-ir.log.gz`: !9592 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3109, file: !1604, line: 100, baseType: !9593, size: 64, offset: 128)
- `rt-busybox-timestamp-20261015-03/timestamp2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/timestamp2-idioms.bc", "-o", "/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/timestamp2-assembly.bc"], "rc": 0}
- `rt-busybox-timestamp-20261015-03/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-timestamp-20261015-03/allocator2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestamp-20261015-03/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-timestam
- `rt-busybox-timestamp-20261015-03/native/rt_allocator_after-verifier.log.gz`: processed 4778 insns (limit 1000000) max_states_per_insn 17 total_states 49 peak_states 28 mark_read 0
- `rt-busybox-timestamp-20261015-03/native/timestamp-native-verifier.log.gz`: processed 166 insns (limit 1000000) max_states_per_insn 2 total_states 10 peak_states 10 mark_read 0
- `rt-busybox-timestamp-20261015-03/native/sigabi-native-verifier.log.gz`: processed 23 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 759 regular files and read 559 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-timestamp-20261015-03/compiled/fault-return-words.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-03/compiled/tracefs-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-03/compiled/fault-trials.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-03/compiled/allocator-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-03/compiled/timestamp-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-03/compiled/fault-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-03/compiled/fault-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-timestamp-20261015-03/compiled/sigabi-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

133 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-timestamp-20261015-03.001.csv](rt-busybox-timestamp-20261015-03.001.csv), [rt-busybox-timestamp-20261015-03.002.csv](rt-busybox-timestamp-20261015-03.002.csv), [rt-busybox-timestamp-20261015-03.003.csv](rt-busybox-timestamp-20261015-03.003.csv).
