# rt-wheel-layout-regression-20261013-03

Recorded 2026-10-10 from `results/rt-wheel-layout-regression-20261013-03`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/wheel-layout-analysis.md](../../archive/experiments/rt-component-runtime/wheel-layout-analysis.md):

> Primary raw evidence is `results/rt-wheel-layout-20261013-03` and
> `results/rt-wheel-layout-regression-20261013-03`. Each runs native Linux source
> and compiled eBPF in **separate** KVM guests on L1 Linux 7.1.8 #6 SMP PREEMPT,
> Clang/LLD 18.1.3, four guest CPUs and 1 GiB. Image
> `.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage` has SHA256
> `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
> The compiler comes from `results/rt-vm-registered-direct-20261013-02`, with all
> selected plugins/stages retained in `compiler-record.json.gz`. Native source
> selection, actual emitted objects/IR, generated C, BTF schema, contracts,
> command logs, verifier logs, guest consoles and work archives stay compressed.
> Context, programs,
> verifier, verdicts.

Recorded command/input/tool observations:

- `rt-wheel-layout-regression-20261013-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !28, splitDebugInlining: false, nameTableKind: None)
- `rt-wheel-layout-regression-20261013-03/entry2-ir.log.gz`: !54 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-wheel-layout-regression-20261013-03/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-wheel-layout-regression-20261013-03/context.json.gz`: load_failure=false
- `rt-wheel-layout-regression-20261013-03/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-wheel-layout-regression-20261013-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-wheel-layout-regression-20261013-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-wheel-layout-regression-20261013-03/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-wheel-layout-regression-20261013-03/native/component-8-verifier.log.gz`: processed 1638 insns (limit 1000000) max_states_per_insn 4 total_states 89 peak_states 209 mark_read 0
- `rt-wheel-layout-regression-20261013-03/native/component-5-verifier.log.gz`: processed 1637 insns (limit 1000000) max_states_per_insn 4 total_states 128 peak_states 247 mark_read 0
- `rt-wheel-layout-regression-20261013-03/native/component-1-verifier.log.gz`: processed 1637 insns (limit 1000000) max_states_per_insn 4 total_states 128 peak_states 247 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 222 regular files and read 153 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-wheel-layout-regression-20261013-03/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-03/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-03/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-03/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-03/compiled/entries.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-wheel-layout-regression-20261013-03.001.csv](rt-wheel-layout-regression-20261013-03.001.csv).
