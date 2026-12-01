# rt-busybox-pcpu-20261012-03.tar.gz

Recorded 2026-10-10 from `results/rt-busybox-pcpu-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/pcpu-analysis.md](../../archive/experiments/rt-component-runtime/pcpu-analysis.md):

> Raw runs are 02,
> 03,
> 04 and
> 05.
> Attempt/results CSV keeps failures separate from execution.
> Run 02's native comparison completes, but the compiled worker rejects with
> `R1 invalid mem access 'mem_or_null'`: the export lacked formal descriptions
> when the existing memory-contract pass ran. The repaired compiler supplies
> those descriptions before lowering. The existing pass derives the bounded
> writable extent through the internal call and emits its checked contract;
> the exporter adds no trust or nonnull assumption. Run 03 then admits and matches.

Recorded command/input/tool observations:

- `rt-busybox-pcpu-20261012-03/v2-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-pcpu-20261012-03/v2-ir.log.gz`: !7547 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7548, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7549, retainedTypes: !7994, globals: !15533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-pcpu-20261012-03/v2-ir.log.gz`: !15538 = distinct !DICompileUnit(language: DW_LANG_C11, file: !15539, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15540, retainedTypes: !23426, globals: !23861, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-busybox-pcpu-20261012-03/summary.json.gz`: failures=0
- `rt-busybox-pcpu-20261012-03/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-busybox-pcpu-20261012-03/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/stale-idioms.bc"], "rc": 0}
- `rt-busybox-pcpu-20261012-03/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-busybox-pcpu-20261012-03/work/v2-assembly.bc"], "rc": 0}
- `rt-busybox-pcpu-20261012-03/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-busybox-pcpu-20261012-03/caller-ir.log.gz`: !4206 = !DILocalVariable(name: "error", scope: !4207, file: !4082, line: 21, type: !61)
- `rt-busybox-pcpu-20261012-03/caller-ir.log.gz`: !4278 = !DILocalVariable(name: "error", scope: !4279, file: !4082, line: 21, type: !61)
- `rt-busybox-pcpu-20261012-03/caller-ir.log.gz`: !4480 = !DILocalVariable(name: "error", scope: !4461, file: !2289, line: 11, type: !61)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 195 regular files and read 128 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-pcpu-20261012-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-03/compiled/export.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-03/compiled/transactions.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-03/compiled/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pcpu-20261012-03/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-pcpu-20261012-03.tar.gz.001.csv](rt-busybox-pcpu-20261012-03.tar.gz.001.csv).
