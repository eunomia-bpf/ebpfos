# rt-runtime-handover-20261012-07.tar.gz

Recorded 2026-10-10 from `results/rt-runtime-handover-20261012-07.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/handover-analysis.md](../../archive/experiments/rt-component-runtime/handover-analysis.md):

> `results/rt-runtime-handover-20261012-07/` repeats the full prior min/max layout
> differential with the updated ELF preparation pass: eight publications,
> 97 complete observations, 112 source calls, 16 copy/publication aborts and four
> inverse-domain refusals match separate native Linux. Its host controls compile
> real external-data imports: matching storage binds; an equal-size reordered
> record refuses with `incompatible field #0 names 'first' and 'second'`.
> No negative object is loaded or executed. No whole-image batch was run.

Recorded command/input/tool observations:

- `rt-runtime-handover-20261012-07/stale-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-runtime-handover-20261012-07/stale-ir.log.gz`: !11 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-runtime-handover-20261012-07/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `rt-runtime-handover-20261012-07/summary.json.gz`: failures=0
- `rt-runtime-handover-20261012-07/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-runtime-handover-20261012-07/global-matching-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-07/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-07/work/global-controls/matching.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-07/work/global-controls/matching-prepared.bc"], "rc": 0}
- `rt-runtime-handover-20261012-07/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-07/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-07/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-07/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-07/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-07/work/stale-idioms.bc"], "rc": 0}
- `rt-runtime-handover-20261012-07/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-07/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-07/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-07/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-07/work/v2-assembly.bc"], "rc": 0}
- `rt-runtime-handover-20261012-07/caller-ir.log.gz`: !3437 = !DILocalVariable(name: "error", scope: !3438, file: !3219, line: 21, type: !30)
- `rt-runtime-handover-20261012-07/caller-ir.log.gz`: !3654 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !3643, file: !271, line: 17, baseType: !30, size: 32, offset: 896)
- `rt-runtime-handover-20261012-07/caller-ir.log.gz`: !3659 = !DILocalVariable(name: "error", scope: !3627, file: !1350, line: 11, type: !30)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 222 regular files and read 156 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-runtime-handover-20261012-07/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-07/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-07/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-07/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-07/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-07/compiled/transactions.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-07/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-07/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-runtime-handover-20261012-07.tar.gz.001.csv](rt-runtime-handover-20261012-07.tar.gz.001.csv), [rt-runtime-handover-20261012-07.tar.gz.002.csv](rt-runtime-handover-20261012-07.tar.gz.002.csv), [rt-runtime-handover-20261012-07.tar.gz.003.csv](rt-runtime-handover-20261012-07.tar.gz.003.csv).
