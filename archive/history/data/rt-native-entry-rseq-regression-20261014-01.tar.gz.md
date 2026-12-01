# rt-native-entry-rseq-regression-20261014-01.tar.gz

Recorded 2026-10-10 from `results/rt-native-entry-rseq-regression-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/README.md](../../archive/experiments/rt-component-runtime/native-entry/README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/native-entry/run.py \
>   --out results/rt-native-entry-replay
> python3 archive/experiments/rt-component-runtime/native-entry/extract.py \
>   --run results/rt-native-entry-replay \
>   --regression results/rt-native-entry-rseq-regression-20261014-01 \
>   --out /tmp/rt-native-entry-replay-tables
> ```

Recorded command/input/tool observations:

- `rt-native-entry-rseq-regression-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !85, globals: !161, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-rseq-regression-20261014-01/component2-ir.log.gz`: !185 = distinct !DICompileUnit(language: DW_LANG_C11, file: !186, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-rseq-regression-20261014-01/component2-ir.log.gz`: !188 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-native-entry-rseq-regression-20261014-01/component2-ir.log.gz`: !634 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !635}
- `rt-native-entry-rseq-regression-20261014-01/component2-ir.log.gz`: !1396 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1397}
- `rt-native-entry-rseq-regression-20261014-01/provider1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/fences.so", "-load-pass-pl
- `rt-native-entry-rseq-regression-20261014-01/provider1-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-native-entry-rseq-regression-20261014-01/provider2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/fences.so", "-load-pass-pl
- `rt-native-entry-rseq-regression-20261014-01/native/counts.csv.gz`: numeric.calls.count=34
- `rt-native-entry-rseq-regression-20261014-01/provider2-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repo
- `rt-native-entry-rseq-regression-20261014-01/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/context1.bc", "-o", "/workspaces/repository/results/rt-native-entry-rseq-regression-20261014-01/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 188 regular files and read 122 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-native-entry-rseq-regression-20261014-01/compiled/removal-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-entry-rseq-regression-20261014-01/compiled/removals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-entry-rseq-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-entry-rseq-regression-20261014-01/compiled/refusals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-entry-rseq-regression-20261014-01/compiled/switches.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-entry-rseq-regression-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-entry-rseq-regression-20261014-01/compiled/remove-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-native-entry-rseq-regression-20261014-01/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-native-entry-rseq-regression-20261014-01.tar.gz.001.csv](rt-native-entry-rseq-regression-20261014-01.tar.gz.001.csv).
