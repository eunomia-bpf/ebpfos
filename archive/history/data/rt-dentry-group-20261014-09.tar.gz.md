# rt-dentry-group-20261014-09.tar.gz

Recorded 2026-10-10 from `results/rt-dentry-group-20261014-09.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt dentry group 20261014 09. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-dentry-group-20261014-09/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !266, globals: !847, splitDebugInlining: false, nameTableKind: None)
- `rt-dentry-group-20261014-09/entry2-ir.log.gz`: !870 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-dentry-group-20261014-09/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !266, globals: !847, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-dentry-group-20261014-09/entry2-ir.log.gz`: !3780 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3773, file: !3726, line: 100, baseType: !3781, size: 64, offset: 128)
- `rt-dentry-group-20261014-09/entry2-ir.log.gz`: !7215 = !DIEnumerator(name: "FS_CONTEXT_FAILED", value: 6)
- `rt-dentry-group-20261014-09/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-dentry-group-20261014-09/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-dentry-group-20261014-09/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-dentry-group-20261014-09/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/comp
- `rt-dentry-group-20261014-09/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/comp
- `rt-dentry-group-20261014-09/native/component-5-verifier.log.gz`: processed 724 insns (limit 1000000) max_states_per_insn 5 total_states 66 peak_states 67 mark_read 0
- `rt-dentry-group-20261014-09/native/component-1-verifier.log.gz`: processed 724 insns (limit 1000000) max_states_per_insn 5 total_states 66 peak_states 67 mark_read 0
- `rt-dentry-group-20261014-09/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-09/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-dentry-group-20261014-09/work/context1.bc", "-o", "/workspaces/repository/results/rt-dentry-group-20261014-09/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 241 regular files and read 163 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-dentry-group-20261014-09/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-group-20261014-09/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-group-20261014-09/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-group-20261014-09/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-group-20261014-09/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-group-20261014-09/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-group-20261014-09/native/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-group-20261014-09/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-dentry-group-20261014-09.tar.gz.001.csv](rt-dentry-group-20261014-09.tar.gz.001.csv).
