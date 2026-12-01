# rt-export-effects-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-export-effects-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/effects-analysis.md](../../archive/experiments/rt-component-runtime/effects-analysis.md):

> - `results/rt-export-effects-20261012-03/`: final differential and complete
>   source/compiler snapshots, object files, native binaries, KVM transport,
>   admission logs, observations and timings; scratch retained as `work.tar.gz`.
> - `results/rt-export-effects-20261012-01/` and `-02/`: passing native histories
>   followed by compiled admission failures, with a detailed control-only KVM
>   retry of each unchanged BPF object under `compiled-diagnostic/`.
> - `results/rt-export-effects-regression-20261012-01/`: existing publication
>   workload rerun without the journal, in separate native/compiled guests.

Recorded command/input/tool observations:

- `rt-export-effects-20261012-01/compiled-diagnostic/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026
- `rt-export-effects-20261012-01/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `rt-export-effects-20261012-01/v2-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-export-effects-20261012-01/compiled-diagnostic/control.log.gz`: libbpf: prog 'rt_switch_control': BPF program load failed: -EACCES
- `rt-export-effects-20261012-01/compiled-diagnostic/control.log.gz`: libbpf: prog 'rt_switch_control': failed to load: -EACCES
- `rt-export-effects-20261012-01/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-export-effects-20261012-01/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-export-effects-20261012-01/work/v2-assembly.bc"], "rc": 0}
- `rt-export-effects-20261012-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-export-effects-20261012-01/caller-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-export-effects-20261012-01/work/compi
- `rt-export-effects-20261012-01/caller-ir.log.gz`: !2883 = !DILocalVariable(name: "error", scope: !2884, file: !2461, line: 17, type: !22)
- `rt-export-effects-20261012-01/caller-ir.log.gz`: !3166 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !3155, file: !409, line: 17, baseType: !22, size: 32, offset: 896)
- `rt-export-effects-20261012-01/caller-ir.log.gz`: !3171 = !DILocalVariable(name: "error", scope: !3139, file: !1473, line: 10, type: !22)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 179 regular files and read 128 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-export-effects-20261012-01/compiled-diagnostic/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-effects-20261012-01/baseline-extract-check/switch-cases.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-effects-20261012-01/baseline-extract-check/switch.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-effects-20261012-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-effects-20261012-01/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-effects-20261012-01/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-effects-20261012-01/native/journals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-export-effects-20261012-01/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-export-effects-20261012-01.tar.gz.001.csv](rt-export-effects-20261012-01.tar.gz.001.csv).
