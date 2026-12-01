# rt-busybox-multi-20261014-02

Recorded 2026-10-10 from `results/rt-busybox-multi-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/multi-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/multi-analysis.md):

> Final execution is `results/rt-busybox-multi-20261014-02/`. Native Linux boots
> and runs separately; it keeps its original definitions throughout. The
> compiled guest loads all 22 replacement programs before their publications.
> Each component begins ABSENT/epoch zero and publishes through its compiled
> set binder at epoch one.

Recorded command/input/tool observations:

- `rt-busybox-multi-20261014-02/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !344, globals: !828, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-multi-20261014-02/component2-ir.log.gz`: !873 = distinct !DICompileUnit(language: DW_LANG_C11, file: !874, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !875, retainedTypes: !940, globals: !1007, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-multi-20261014-02/component2-ir.log.gz`: !1014 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1015, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1016, retainedTypes: !1569, globals: !6009, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-busybox-multi-20261014-02/component2-ir.log.gz`: !1516 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-busybox-multi-20261014-02/component2-ir.log.gz`: !1517 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-busybox-multi-20261014-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-busybox-multi-20261014-02/secondary2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/compiler/lo
- `rt-busybox-multi-20261014-02/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-02/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-multi-20261014-02/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-multi-20261014-02/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-multi-20261014-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-busybox-multi-20261014-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-busybox-multi-20261014-02/native/native-pelt-observer-verifier.log.gz`: processed 57 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 278 regular files and read 193 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-multi-20261014-02/compiled/final-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-multi-20261014-02/compiled/secondary-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-multi-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-multi-20261014-02/compiled/counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-multi-20261014-02/compiled/secondary-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-multi-20261014-02/compiled/merge-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-multi-20261014-02/compiled/exec-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-multi-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

36 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-multi-20261014-02.001.csv](rt-busybox-multi-20261014-02.001.csv).
