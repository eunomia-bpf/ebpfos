# rt-busybox-rseq-entry-20261014-06

Recorded 2026-10-10 from `results/rt-busybox-rseq-entry-20261014-06`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/rseq-entry/analysis.md](../../archive/experiments/rt-component-runtime/rseq-entry/analysis.md):

> The final differential is `results/rt-busybox-rseq-entry-20261014-06/`.
> It executes original `__x64_sys_rseq` through a compiled entry on actual
> BusyBox process startup, rather than sending a copied file object to a private
> request fixture. RSEQ is disabled in the configured Linux kernel, making this
> an intentionally small, stateless first entry. The installed window has
> **129 exits and 129 direct compiled source calls**, with zero bad source or
> observed returns. Native Linux runs separately: the same window has129 exits
> and no compiled calls. Each includes64 explicit syscall inputs and65 BusyBox
> startup entries. All192 explicit results across before/installed/removed
> windows and all16 BusyBox copy/compare outputs match; both guests report zero
> failures. Extracted counts, cases, verdict.

Recorded command/input/tool observations:

- `rt-busybox-rseq-entry-20261014-06/component-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !85, globals: !150, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-rseq-entry-20261014-06/component-ir.log.gz`: !157 = distinct !DICompileUnit(language: DW_LANG_C11, file: !158, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-rseq-entry-20261014-06/component-ir.log.gz`: !160 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-busybox-rseq-entry-20261014-06/host-unused-imports.log.gz`: "name": "source-layout-mismatch",
- `rt-busybox-rseq-entry-20261014-06/component-ir.log.gz`: !606 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !607}
- `rt-busybox-rseq-entry-20261014-06/entry-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-busy
- `rt-busybox-rseq-entry-20261014-06/entry-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/entry-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/entry-memory-lowering.bc"], "rc": 0}
- `rt-busybox-rseq-entry-20261014-06/provider-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-rseq-entry-20261014-06/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-busybox-rseq-entry-202
- `rt-busybox-rseq-entry-20261014-06/native/operations.csv.gz`: numeric.elapsed_ns.max=1150210.0
- `rt-busybox-rseq-entry-20261014-06/native/operations.csv.gz`: numeric.elapsed_ns.sum=2341230.0
- `rt-busybox-rseq-entry-20261014-06/native/wrong-verifier.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 127 regular files and read 92 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-rseq-entry-20261014-06/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-rseq-entry-20261014-06/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-busybox-rseq-entry-20261014-06.001.csv](rt-busybox-rseq-entry-20261014-06.001.csv).
