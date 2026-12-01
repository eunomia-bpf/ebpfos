# rt-pcpu-arrivals-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-pcpu-arrivals-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/pcpu-arrivals-analysis.md](../../archive/experiments/rt-component-runtime/pcpu-arrivals-analysis.md):

> Run 01 builds and executes the
> arrival-enabled graph. Run 02
> rebuilds the default graph without arrivals: the original 225 observations,
> 368 calls and eight publications still match. Run 04
> reuses run 01's unchanged component object and native source objects, with the
> stronger expected-input checks in the observation controller. All complete
> normalized storage, input, source and journal tables match between separate
> native/eBPF guests. Large hex dumps remain compressed in raw results.

Recorded command/input/tool observations:

- `rt-pcpu-arrivals-20261012-01/v2-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)
- `rt-pcpu-arrivals-20261012-01/v2-ir.log.gz`: !7547 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7548, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7549, retainedTypes: !7994, globals: !15533, splitDebugInlining: false, nameTableKind: None)
- `rt-pcpu-arrivals-20261012-01/v2-ir.log.gz`: !15538 = distinct !DICompileUnit(language: DW_LANG_C11, file: !15539, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15540, retainedTypes: !23426, globals: !23861, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-pcpu-arrivals-20261012-01/summary.json.gz`: failures=0
- `rt-pcpu-arrivals-20261012-01/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-pcpu-arrivals-20261012-01/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/stale-idioms.bc"], "rc": 0}
- `rt-pcpu-arrivals-20261012-01/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-pcpu-arrivals-20261012-01/work/v2-assembly.bc"], "rc": 0}
- `rt-pcpu-arrivals-20261012-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-pcpu-arrivals-20261012-01/caller-ir.log.gz`: !4857 = !DILocalVariable(name: "error", scope: !4858, file: !4733, line: 21, type: !68)
- `rt-pcpu-arrivals-20261012-01/caller-ir.log.gz`: !4929 = !DILocalVariable(name: "error", scope: !4930, file: !4733, line: 21, type: !68)
- `rt-pcpu-arrivals-20261012-01/caller-ir.log.gz`: !5131 = !DILocalVariable(name: "error", scope: !5112, file: !2453, line: 11, type: !68)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 209 regular files and read 140 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-pcpu-arrivals-20261012-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-01/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-01/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-01/compiled/arrivals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pcpu-arrivals-20261012-01/compiled/ordinary-times.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-pcpu-arrivals-20261012-01.tar.gz.001.csv](rt-pcpu-arrivals-20261012-01.tar.gz.001.csv).
