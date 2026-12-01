# rt-runtime-handover-20261012-08.tar.gz

Recorded 2026-10-10 from `results/rt-runtime-handover-20261012-08.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/handover-analysis.md](../../archive/experiments/rt-component-runtime/handover-analysis.md):

> `results/rt-runtime-handover-20261012-08/` runs separate native and eBPF guests
> on the same existing L1 image, with four virtual CPUs. Native executes the same
> C runtime policy and the unmodified selected Linux min/max algorithm. The
> native-only adapter transfers named fields to the original Linux record;
> eBPF executes the previously prepared reordered-layout source graphs and
> compiled runtime. There is no native fallback or coexistence policy.

Recorded command/input/tool observations:

- `rt-runtime-handover-20261012-08/stale-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !42, splitDebugInlining: false, nameTableKind: None)
- `rt-runtime-handover-20261012-08/stale-ir.log.gz`: !224 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-runtime-handover-20261012-08/rt1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !42, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-runtime-handover-20261012-08/summary.json.gz`: failures=0
- `rt-runtime-handover-20261012-08/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-runtime-handover-20261012-08/rt2-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-08/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-08/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-08/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-08/work/rt2-optimized-input.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-08/work/rt2-idioms.bc"], "rc": 0}
- `rt-runtime-handover-20261012-08/global-matching-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-08/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-08/work/global-controls/matching.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-08/work/global-controls/matching-prepared.bc"], "rc": 0}
- `rt-runtime-handover-20261012-08/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-08/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-08/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-08/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-08/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-08/work/stale-idioms.bc"], "rc": 0}
- `rt-runtime-handover-20261012-08/caller-ir.log.gz`: !3376 = !DILocalVariable(name: "error", scope: !3370, file: !1210, line: 101, type: !61)
- `rt-runtime-handover-20261012-08/caller-ir.log.gz`: !3562 = !DILocalVariable(name: "result", scope: !3552, file: !356, line: 44, type: !415)
- `rt-runtime-handover-20261012-08/caller-ir.log.gz`: !3897 = !DILocalVariable(name: "error", scope: !3878, file: !2206, line: 11, type: !61)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 285 regular files and read 207 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-runtime-handover-20261012-08/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-08/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-08/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-08/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-08/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-08/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-08/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-08/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-runtime-handover-20261012-08.tar.gz.001.csv](rt-runtime-handover-20261012-08.tar.gz.001.csv), [rt-runtime-handover-20261012-08.tar.gz.002.csv](rt-runtime-handover-20261012-08.tar.gz.002.csv).
