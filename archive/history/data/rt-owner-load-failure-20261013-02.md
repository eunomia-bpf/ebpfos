# rt-owner-load-failure-20261013-02

Recorded 2026-10-10 from `results/rt-owner-load-failure-20261013-02`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt owner load failure 20261013 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-owner-load-failure-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)
- `rt-owner-load-failure-20261013-02/entry2-ir.log.gz`: !4386 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-owner-load-failure-20261013-02/owner2-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !843, globals: !2105, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-owner-load-failure-20261013-02/manager2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owner-load-failure-20261013-02/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-owner-load-failure-20261013-02/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-owner-load-failure-20261013-02/work/manager2-idioms.bc", "-o", "/workspaces/repository/results/rt-owner-load-failure-20261013-02/work/manager2-assembly.bc"], "rc": 0}
- `rt-owner-load-failure-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-owner-load-failure-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-owner-load-failure-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-owner-load-failure-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-owner-load-failure-20261013-02/execution_effects-native.log.gz`: {"argv": ["clang-18", "-O2", "-g", "-fshort-wchar", "-funsigned-char", "-fno-vectorize", "-fno-slp-vectorize", "-fno-eliminate-unused-debug-types", "-I", "/workspaces/repository/archive/experiments/rt-component-runtime", "-I", "/workspaces/repository/kernel/tools/include/uapi", "-DRT_REGISTERED_STORAGE", "-DRT_STORAGE_ROTATION", "-DRT_VM_MANAGER_HANDOVER", "-DRT_RUNTIME_PARKING", "-DRT_STORAGE_WRITER_HOLD", "-DEBPFOS_TEST_STORAGE_WRITER_HOLD", "-DRT_PARKING_HANDOVER", "-DRT_OWNER_REPLY_TEST", "-DRT_OWNER_HANDOVER", "-DRT_OWNER_ABORT", "-DRT_OWNER_LOAD_FAILURE", "-DRT_REGISTERED_ARRIVALS", "-DRT_REGISTERED_ENTRY", "-DRT_REFERENCE_HOLD_DELAY"
- `rt-owner-load-failure-20261013-02/native/child-7-verifier.log.gz`: stack depth 24+0+0
- `rt-owner-load-failure-20261013-02/native/child-7-verifier.log.gz`: processed 359 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0
- `rt-owner-load-failure-20261013-02/native/owner-rejected-4-verifier.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 524 regular files and read 419 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-owner-load-failure-20261013-02/compiled/reference-handover.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-load-failure-20261013-02/compiled/owner-load-failure-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-load-failure-20261013-02/compiled/parking-owner-frames.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-load-failure-20261013-02/compiled/runtime-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-load-failure-20261013-02/compiled/reference-handover-meta.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-load-failure-20261013-02/compiled/parking-owner-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-load-failure-20261013-02/compiled/parking-owner.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-owner-load-failure-20261013-02/compiled/owner-handover-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

110 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-owner-load-failure-20261013-02.001.csv](rt-owner-load-failure-20261013-02.001.csv), [rt-owner-load-failure-20261013-02.002.csv](rt-owner-load-failure-20261013-02.002.csv), [rt-owner-load-failure-20261013-02.003.csv](rt-owner-load-failure-20261013-02.003.csv), [rt-owner-load-failure-20261013-02.004.csv](rt-owner-load-failure-20261013-02.004.csv), [rt-owner-load-failure-20261013-02.005.csv](rt-owner-load-failure-20261013-02.005.csv), [rt-owner-load-failure-20261013-02.006.csv](rt-owner-load-failure-20261013-02.006.csv), [rt-owner-load-failure-20261013-02.007.csv](rt-owner-load-failure-20261013-02.007.csv).
