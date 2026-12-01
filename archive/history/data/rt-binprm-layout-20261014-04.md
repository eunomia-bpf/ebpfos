# rt-binprm-layout-20261014-04

Recorded 2026-10-10 from `results/rt-binprm-layout-20261014-04`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/binprm-layout-analysis.md](../../archive/experiments/rt-component-runtime/binprm-layout-analysis.md):

> - rt-binprm-layout-20261014-01:
>   generated BTF declarations are included directly and through the layout
>   header, producing duplicate records/enumerators. No KVM. The shared C++
>   header generator now emits `#pragma once`.
> - rt-binprm-layout-20261014-02:
>   nested pointer extent is unknown because the pointer-free planner supplied
>   no ABI. The field-specific host retry identifies `linux_binprm.vma`, size
>   `-1`, in the 408-byte record. No KVM. Actual ELF pointer width repairs the
>   guarded policy without guessing the host width.
> - rt-binprm-layout-20261014-03:
>   all eBPF objects emit, then the C++ controller uses an unqualified
>   `rt_runtime_owner` type hidden by its global variable. No KVM. The explicit
>   `struct` tag repairs compilation; all five emitted executables equal final.
> - rt-binprm-layout-20261014-04:
>   both KVM guests pass every execution check. Reporting then refuses because
>   the schema's default signed `char` differs from the product's unsigned
>   `char` in `linux_binprm.buf`. BTF versions correctly distinguish them; equal
>   sizes/offsets and matching finite execution do not close the type contract.
>   Original report failure/source, schema and contracts remain unchanged.

Recorded command/input/tool observations:

- `rt-binprm-layout-20261014-04/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !73, globals: !152, splitDebugInlining: false, nameTableKind: None)
- `rt-binprm-layout-20261014-04/entry2-ir.log.gz`: !178 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-binprm-layout-20261014-04/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-binprm-layout-20261014-04/entry2-ir.log.gz`: !1415 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1294, file: !1229, line: 100, baseType: !1416, size: 64, offset: 128)
- `rt-binprm-layout-20261014-04/entry2-ir.log.gz`: !5060 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !5047, file: !3043, line: 1318, baseType: !581, size: 8, offset: 392)
- `rt-binprm-layout-20261014-04/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-binprm-layout-20261014-04/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-binprm-layout-20261014-04/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-binprm-layout-20261014-04/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/wor
- `rt-binprm-layout-20261014-04/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-layout-20261014-04/wor
- `rt-binprm-layout-20261014-04/native/component-8-verifier.log.gz`: processed 1599 insns (limit 1000000) max_states_per_insn 4 total_states 86 peak_states 210 mark_read 0
- `rt-binprm-layout-20261014-04/native/component-5-verifier.log.gz`: processed 1602 insns (limit 1000000) max_states_per_insn 4 total_states 85 peak_states 209 mark_read 0
- `rt-binprm-layout-20261014-04/native/component-1-verifier.log.gz`: processed 1602 insns (limit 1000000) max_states_per_insn 4 total_states 85 peak_states 209 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 263 regular files and read 176 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-binprm-layout-20261014-04/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-layout-20261014-04/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-layout-20261014-04/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-layout-20261014-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-layout-20261014-04/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-layout-20261014-04/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-layout-20261014-04/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-binprm-layout-20261014-04/compiled/pointer-raw.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

24 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-binprm-layout-20261014-04.001.csv](rt-binprm-layout-20261014-04.001.csv).
