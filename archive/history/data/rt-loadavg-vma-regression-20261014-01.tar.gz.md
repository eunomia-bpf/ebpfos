# rt-loadavg-vma-regression-20261014-01.tar.gz

Recorded 2026-10-10 from `results/rt-loadavg-vma-regression-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/loadavg-group-analysis.md](../../archive/experiments/rt-component-runtime/loadavg-group-analysis.md):

> - `results/rt-loadavg-selection-20261014-01/`: two-body selection, exact alias
>   binding, original and incorrectly pruned inputs, header probes and commands.
> - `results/rt-loadavg-group-20261014-01/`: retired input failure, no guest.
> - `results/rt-loadavg-group-20261014-02/`: native alias failure, no guest.
> - `results/rt-loadavg-group-20261014-03/`: two completed but semantically wrong
>   guests and the independent initializer rejection.
> - `results/rt-loadavg-group-20261014-04/`: two corrected guests, complete-input
>   global declaration audit and intermediate host negative control.
> - `results/rt-loadavg-group-20261014-05/`: final two guests, 26-check extract,
>   missing-state control, actual tools/objects and source snapshot.
> - `results/rt-loadavg-vma-regression-20261014-01/`: separate regression pair,
>   executed runner and later default-provider update snapshot.

Recorded command/input/tool observations:

- `rt-loadavg-vma-regression-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !343, globals: !783, splitDebugInlining: false, nameTableKind: None)
- `rt-loadavg-vma-regression-20261014-01/component2-ir.log.gz`: !801 = distinct !DICompileUnit(language: DW_LANG_C11, file: !802, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-loadavg-vma-regression-20261014-01/component2-ir.log.gz`: !803 = distinct !DICompileUnit(language: DW_LANG_C11, file: !804, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-loadavg-vma-regression-20261014-01/component2-ir.log.gz`: !2084 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1841, file: !1776, line: 100, baseType: !2085, size: 64, offset: 128)
- `rt-loadavg-vma-regression-20261014-01/component2-ir.log.gz`: !5615 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !5602, file: !3598, line: 1318, baseType: !1135, size: 8, offset: 392)
- `rt-loadavg-vma-regression-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/runtime-compiler/identities.so
- `rt-loadavg-vma-regression-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-loadavg-vma-regression-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-loadavg-vma-regression-20261014-01/btf-report.json.gz`: type_versions.seqcount[1].size=4
- `rt-loadavg-vma-regression-20261014-01/btf-report.json.gz`: type_versions.seqcount[1].version=cfb74320d9c8978e4866976d64fe5079c97f21f8e31a76f2c4c1ed0004a0666d
- `rt-loadavg-vma-regression-20261014-01/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/context1.bc", "-o", "/workspaces/repository/results/rt-loadavg-vma-regression-20261014-01/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 232 regular files and read 155 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-loadavg-vma-regression-20261014-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-vma-regression-20261014-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-vma-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-vma-regression-20261014-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-vma-regression-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-vma-regression-20261014-01/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-vma-regression-20261014-01/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loadavg-vma-regression-20261014-01/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-loadavg-vma-regression-20261014-01.tar.gz.001.csv](rt-loadavg-vma-regression-20261014-01.tar.gz.001.csv), [rt-loadavg-vma-regression-20261014-01.tar.gz.002.csv](rt-loadavg-vma-regression-20261014-01.tar.gz.002.csv).
