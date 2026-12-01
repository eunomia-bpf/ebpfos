# rt-random-link-regression-20261015-01

Recorded 2026-10-10 from `results/rt-random-link-regression-20261015-01`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/random-link-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/random-link-analysis.md):

> - `results/rt-random-native-image-20261015-01/`: initial native registration link.
> - `results/rt-busybox-random-link-20261015-01/`: complete native workload and real compiled load refusal; no replacement credit.
> - `results/rt-random-native-registry-20261015-01/`: KVM registration readback.
> - `results/rt-random-filter-diagnostic-20261015-01/` and `-02/`: exact context and rejecting-filter diagnostics, with temporary sources.
> - `results/rt-random-native-image-20261015-02/`: repaired scoped link, retained images/native objects and round-trip archive readback.
> - `results/rt-busybox-random-link-20261015-02/`: final native/compiled pair, source and compiler snapshots, failed initial report and final extraction.
> - `results/rt-random-link-regression-20261015-01/`: fresh preceding native/compiled pair on the repaired image.
> - `results/rt-random-filter-contexts-20261015-01/` and `-02/`: initial and corrected context controls; only the second receives template-check credit.

Recorded command/input/tool observations:

- `rt-random-link-regression-20261015-01/component8-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !704, globals: !1533, splitDebugInlining: false, nameTableKind: None)
- `rt-random-link-regression-20261015-01/component8-ir.log.gz`: !1583 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1584, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1585, retainedTypes: !2584, globals: !929, splitDebugInlining: false, nameTableKind: None)
- `rt-random-link-regression-20261015-01/component8-ir.log.gz`: !10878 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-random-link-regression-20261015-01/component8-ir.log.gz`: !7384 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !7374, file: !2091, line: 1334, baseType: !2780, size: 8, offset: 392)
- `rt-random-link-regression-20261015-01/component8-ir.log.gz`: !9592 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3109, file: !1604, line: 100, baseType: !9593, size: 64, offset: 128)
- `rt-random-link-regression-20261015-01/timestamp2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-random-link-regression-20261015-01/work/timestamp2-idioms.bc", "-o", "/workspaces/repository/results/rt-random-link-regression-20261015-01/work/timestamp2-assembly.bc"], "rc": 0}
- `rt-random-link-regression-20261015-01/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-random-link-regression-20261015-01/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-random-link-regression-20261015-01/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-random-link-regression-20261015-01/pending1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-random-link-regression-20261015-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/re
- `rt-random-link-regression-20261015-01/native/timestamp-native-verifier.log.gz`: processed 166 insns (limit 1000000) max_states_per_insn 2 total_states 10 peak_states 10 mark_read 0
- `rt-random-link-regression-20261015-01/native/rt_anon_native_exit-verifier.log.gz`: processed 59 insns (limit 1000000) max_states_per_insn 1 total_states 4 peak_states 4 mark_read 0
- `rt-random-link-regression-20261015-01/native/sigabi-native-verifier.log.gz`: processed 23 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,109 regular files and read 776 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-random-link-regression-20261015-01/compiled/wait-publication-1.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-random-link-regression-20261015-01/compiled/pending-delivery-1.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-random-link-regression-20261015-01/compiled/wait-times-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-random-link-regression-20261015-01/compiled/wait-gate-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-random-link-regression-20261015-01/compiled/timestamp-clock-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-random-link-regression-20261015-01/compiled/timestamp-clock-4.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-random-link-regression-20261015-01/compiled/pending-delivery-7.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-random-link-regression-20261015-01/compiled/wait-cases-6.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

288 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-random-link-regression-20261015-01.001.csv](rt-random-link-regression-20261015-01.001.csv), [rt-random-link-regression-20261015-01.002.csv](rt-random-link-regression-20261015-01.002.csv), [rt-random-link-regression-20261015-01.003.csv](rt-random-link-regression-20261015-01.003.csv), [rt-random-link-regression-20261015-01.004.csv](rt-random-link-regression-20261015-01.004.csv), [rt-random-link-regression-20261015-01.005.csv](rt-random-link-regression-20261015-01.005.csv).
