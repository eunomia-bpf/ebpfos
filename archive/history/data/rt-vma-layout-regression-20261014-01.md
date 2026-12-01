# rt-vma-layout-regression-20261014-01

Recorded 2026-10-10 from `results/rt-vma-layout-regression-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/vma-layout-analysis.md](../../archive/experiments/rt-component-runtime/vma-layout-analysis.md):

> - `results/rt-vma-layout-20261014-01/`: host generation refuses the empty
>   `mm_cid` record before any guest.
> - `results/rt-vma-layout-20261014-02/`: the old bitfield-negative assertion
>   stops the host regression; the new supported behavior gets positive controls.
> - `results/rt-vma-layout-20261014-03/`: an orchestration tuple error stops
>   before schema generation or any guest.
> - `results/rt-vma-layout-20261014-04/`: contract extraction refuses the
>   declaration-only storage root omitted from emitted BTF. Strong owned-map
>   definitions repair it; no contract check is relaxed.
> - `results/rt-vma-layout-20261014-05/`: both final guests pass. It also retains
>   host repair notes, the later dentry C comparison and final extraction.
> - `results/rt-vma-layout-regression-20261014-01/`: both fresh regression guests
>   pass with complete preceding histories, executable objects and contracts.

Recorded command/input/tool observations:

- `rt-vma-layout-regression-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !343, globals: !783, splitDebugInlining: false, nameTableKind: None)
- `rt-vma-layout-regression-20261014-01/component2-ir.log.gz`: !801 = distinct !DICompileUnit(language: DW_LANG_C11, file: !802, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-vma-layout-regression-20261014-01/component2-ir.log.gz`: !803 = distinct !DICompileUnit(language: DW_LANG_C11, file: !804, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-vma-layout-regression-20261014-01/component2-ir.log.gz`: !2084 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1841, file: !1776, line: 100, baseType: !2085, size: 64, offset: 128)
- `rt-vma-layout-regression-20261014-01/component2-ir.log.gz`: !5615 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !5602, file: !3598, line: 1318, baseType: !1135, size: 8, offset: 392)
- `rt-vma-layout-regression-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/runtime-compiler/identities.so", "-
- `rt-vma-layout-regression-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-vma-layout-regression-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-vma-layout-regression-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-vma-layout-regression-20261014-01/native/component-8-verifier.log.gz`: processed 3051 insns (limit 1000000) max_states_per_insn 5 total_states 224 peak_states 219 mark_read 0
- `rt-vma-layout-regression-20261014-01/native/component-5-verifier.log.gz`: processed 3050 insns (limit 1000000) max_states_per_insn 5 total_states 224 peak_states 219 mark_read 0
- `rt-vma-layout-regression-20261014-01/native/component-1-verifier.log.gz`: processed 3050 insns (limit 1000000) max_states_per_insn 5 total_states 224 peak_states 219 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 237 regular files and read 161 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-vma-layout-regression-20261014-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-vma-layout-regression-20261014-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-vma-layout-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-vma-layout-regression-20261014-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-vma-layout-regression-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-vma-layout-regression-20261014-01/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-vma-layout-regression-20261014-01/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-vma-layout-regression-20261014-01/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-vma-layout-regression-20261014-01.001.csv](rt-vma-layout-regression-20261014-01.001.csv), [rt-vma-layout-regression-20261014-01.002.csv](rt-vma-layout-regression-20261014-01.002.csv).
