# rt-dcache-group-20261014-04

Recorded 2026-10-10 from `results/rt-dcache-group-20261014-04`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt dcache group 20261014 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-dcache-group-20261014-04/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !248, globals: !584, splitDebugInlining: false, nameTableKind: None)
- `rt-dcache-group-20261014-04/component2-ir.log.gz`: !612 = distinct !DICompileUnit(language: DW_LANG_C11, file: !613, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !614, retainedTypes: !1167, globals: !5624, splitDebugInlining: false, nameTableKind: None)
- `rt-dcache-group-20261014-04/component2-ir.log.gz`: !5629 = distinct !DICompileUnit(language: DW_LANG_C11, file: !613, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !5630, retainedTypes: !5797, globals: !9735, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-dcache-group-20261014-04/component2-ir.log.gz`: !1114 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-dcache-group-20261014-04/component2-ir.log.gz`: !1115 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-dcache-group-20261014-04/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dcache-group-20261014-04/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-dcache-group-20261014-04/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-dcache-group-20261014-04/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-dcache-group-20261014-04/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-dcache-group-20261014-04/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/resul
- `rt-dcache-group-20261014-04/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dcache-group-20261014-04/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-dcache-group-20261014-04/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-dcache-group-20261014-04/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-dcache-group-20261014-04/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-dcache-group-20261014-04/compiled/v1-d_flags_for_inode-verifier.log.gz`: processed 131 insns (limit 1000000) max_states_per_insn 2 total_states 14 peak_states 14 mark_read 0
- `rt-dcache-group-20261014-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-dcache-group-20261014-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 153 regular files and read 109 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-dcache-group-20261014-04/compiled/operations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dcache-group-20261014-04/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dcache-group-20261014-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dcache-group-20261014-04/native/counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dcache-group-20261014-04/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dcache-group-20261014-04/native/operations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dcache-group-20261014-04/native/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dcache-group-20261014-04/native/call-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-dcache-group-20261014-04.001.csv](rt-dcache-group-20261014-04.001.csv).
