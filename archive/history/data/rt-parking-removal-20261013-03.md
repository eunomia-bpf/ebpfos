# rt-parking-removal-20261013-03

Recorded 2026-10-10 from `results/rt-parking-removal-20261013-03`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt parking removal 20261013 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-parking-removal-20261013-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)
- `rt-parking-removal-20261013-03/entry2-ir.log.gz`: !4386 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-parking-removal-20261013-03/runtime-owner-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !842, globals: !2095, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-parking-removal-20261013-03/entry2-ir.log.gz`: !77 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-parking-removal-20261013-03/entry2-ir.log.gz`: !78 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-parking-removal-20261013-03/manager2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-parking-removal-20261013-03/work/manager2-idioms.bc", "-o", "/workspaces/repository/results/rt-parking-removal-20261013-03/work/manager2-assembly.bc"], "rc": 0}
- `rt-parking-removal-20261013-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-parking-removal-20261013-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-parking-removal-20261013-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-parking-removal-20261013-03/runtime-owner-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-parking-removal-20261013-03/work
- `rt-parking-removal-20261013-03/native/child-11-verifier.log.gz`: processed 371 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0
- `rt-parking-removal-20261013-03/native/child-7-verifier.log.gz`: stack depth 24+0+0
- `rt-parking-removal-20261013-03/native/child-7-verifier.log.gz`: processed 359 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 380 regular files and read 284 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-parking-removal-20261013-03/compiled/reference-handover.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-parking-removal-20261013-03/compiled/runtime-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-parking-removal-20261013-03/compiled/reference-handover-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-parking-removal-20261013-03/compiled/removal-race-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-parking-removal-20261013-03/compiled/storage-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-parking-removal-20261013-03/compiled/registered-storage-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-parking-removal-20261013-03/compiled/ordinary-registered-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-parking-removal-20261013-03/compiled/runtime-parking-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

80 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-parking-removal-20261013-03.001.csv](rt-parking-removal-20261013-03.001.csv), [rt-parking-removal-20261013-03.002.csv](rt-parking-removal-20261013-03.002.csv), [rt-parking-removal-20261013-03.003.csv](rt-parking-removal-20261013-03.003.csv), [rt-parking-removal-20261013-03.004.csv](rt-parking-removal-20261013-03.004.csv), [rt-parking-removal-20261013-03.005.csv](rt-parking-removal-20261013-03.005.csv).
