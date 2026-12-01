# rt-rseq-switch-loading-regression-20261014-01

Recorded 2026-10-10 from `results/rt-rseq-switch-loading-regression-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/rseq-entry/switch-analysis.md](../../archive/experiments/rt-component-runtime/rseq-entry/switch-analysis.md):

> The fresh first-entry regression
> `results/rt-rseq-switch-loading-regression-20261014-01/` uses this new image in
> separate native/compiled KVM guests. Its192 explicit cases, installed129 compiled
> calls (including65 BusyBox starts), load/close behavior and27 extracted checks
> all pass. The component executable equals the preceding step's; the complete
> manager object differs as expected after adding cold APIs. The old close test
> still makes no synchronous link-removal or physical code-free claim.

Recorded command/input/tool observations:

- `rt-rseq-switch-loading-regression-20261014-01/component-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !85, globals: !150, splitDebugInlining: false, nameTableKind: None)
- `rt-rseq-switch-loading-regression-20261014-01/component-ir.log.gz`: !157 = distinct !DICompileUnit(language: DW_LANG_C11, file: !158, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-rseq-switch-loading-regression-20261014-01/component-ir.log.gz`: !160 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-rseq-switch-loading-regression-20261014-01/host-unused-imports.log.gz`: "name": "source-layout-mismatch",
- `rt-rseq-switch-loading-regression-20261014-01/component-ir.log.gz`: !606 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !607}
- `rt-rseq-switch-loading-regression-20261014-01/entry-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/identities.so
- `rt-rseq-switch-loading-regression-20261014-01/entry-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/entry-optimize.bc", "-o", "/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/entry-memory-lowering.bc"], "rc": 0}
- `rt-rseq-switch-loading-regression-20261014-01/provider-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-loading-regression-20261014-01/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspa
- `rt-rseq-switch-loading-regression-20261014-01/native/operations.csv.gz`: numeric.elapsed_ns.max=240092.0
- `rt-rseq-switch-loading-regression-20261014-01/native/operations.csv.gz`: numeric.elapsed_ns.sum=569854.0
- `rt-rseq-switch-loading-regression-20261014-01/native/wrong-verifier.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 130 regular files and read 91 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-rseq-switch-loading-regression-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-rseq-switch-loading-regression-20261014-01/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-rseq-switch-loading-regression-20261014-01.001.csv](rt-rseq-switch-loading-regression-20261014-01.001.csv).
