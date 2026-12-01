# rt-layout-migration-20261012-06.tar.gz

Recorded 2026-10-10 from `results/rt-layout-migration-20261012-06.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/layout-analysis.md](../../archive/experiments/rt-component-runtime/layout-analysis.md):

> - `results/rt-layout-migration-20261012-07/`: final compiler/source snapshots,
>   generated migration C, BTF descriptor, objects, native binaries, KVM transport,
>   actual admission logs, state, timings and complete scratch in `work.tar.gz`.
> - `results/rt-layout-migration-20261012-01/` and `-02/`: host tool-build and
>   object-emission failures; neither ran a guest.
> - `results/rt-layout-migration-20261012-03/`: passing separate KVM differential
>   with the phase-driven publication precursor, before the stale-caller control.
> - `results/rt-layout-migration-20261012-04/`: actual stale-caller linker refusal;
>   the runner misclassified its message and stopped before running a guest.
> - `results/rt-layout-migration-20261012-05/`: passing precursor with that refusal
>   and additional source-call multiplicity assertions.
> - `results/rt-layout-migration-20261012-06/`: passing compiled driver for the
>   successful publication; the final run also drives its partial failure.

Recorded command/input/tool observations:

- `rt-layout-migration-20261012-06/stale-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-layout-migration-20261012-06/stale-ir.log.gz`: !11 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-layout-migration-20261012-06/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `rt-layout-migration-20261012-06/summary.json.gz`: failures=0
- `rt-layout-migration-20261012-06/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-layout-migration-20261012-06/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-layout-migration-20261012-06/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-layout-migration-20261012-06/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-layout-migration-20261012-06/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-layout-migration-20261012-06/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-layout-migration-20261012-06/work/stale-idioms.bc"], "rc": 0}
- `rt-layout-migration-20261012-06/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-layout-migration-20261012-06/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-layout-migration-20261012-06/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-layout-migration-20261012-06/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-layout-migration-20261012-06/work/v2-assembly.bc"], "rc": 0}
- `rt-layout-migration-20261012-06/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-layout-migration-20261012-06/caller-ir.log.gz`: !3200 = !DILocalVariable(name: "error", scope: !3201, file: !2980, line: 21, type: !73)
- `rt-layout-migration-20261012-06/caller-ir.log.gz`: !3420 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !3409, file: !257, line: 17, baseType: !73, size: 32, offset: 896)
- `rt-layout-migration-20261012-06/caller-ir.log.gz`: !3425 = !DILocalVariable(name: "error", scope: !3393, file: !1336, line: 11, type: !73)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 193 regular files and read 133 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-layout-migration-20261012-06/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-layout-migration-20261012-06/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-layout-migration-20261012-06/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-layout-migration-20261012-06/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-layout-migration-20261012-06/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-layout-migration-20261012-06/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-layout-migration-20261012-06/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-layout-migration-20261012-06/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-layout-migration-20261012-06.tar.gz.001.csv](rt-layout-migration-20261012-06.tar.gz.001.csv), [rt-layout-migration-20261012-06.tar.gz.002.csv](rt-layout-migration-20261012-06.tar.gz.002.csv).
