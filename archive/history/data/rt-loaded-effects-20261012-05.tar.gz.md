# rt-loaded-effects-20261012-05.tar.gz

Recorded 2026-10-10 from `results/rt-loaded-effects-20261012-05.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/loaded-effects-analysis.md](../../archive/experiments/rt-component-runtime/loaded-effects-analysis.md):

> Run 04 first completes the new
> policy in both guests. Final run 05
> adds damaged-current inverse refusal and retry. In each of eight trials the old
> source syscall stays active while compiled C loads the new image. Live drain
> and publication refuse. The old entry calls the original helper before and
> after the diagnostic wait and returns entirely in its original variant. After
> join and complete drain, a candidate-selection mismatch refuses.

Recorded command/input/tool observations:

- `rt-loaded-effects-20261012-05/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !855, globals: !2190, splitDebugInlining: false, nameTableKind: None)
- `rt-loaded-effects-20261012-05/entry2-ir.log.gz`: !2214 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-loaded-effects-20261012-05/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !855, globals: !2190, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-loaded-effects-20261012-05/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-loaded-effects-20261012-05/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-loaded-effects-20261012-05/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-loaded-effects-20261012-05/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-loaded-effects-20261012-05/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-loaded-effects-20261012-05/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-
- `rt-loaded-effects-20261012-05/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-05/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-
- `rt-loaded-effects-20261012-05/native/child-5-verifier.log.gz`: processed 757 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0
- `rt-loaded-effects-20261012-05/native/child-7-verifier.log.gz`: stack depth 24+0+0+0
- `rt-loaded-effects-20261012-05/native/child-7-verifier.log.gz`: processed 757 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 175 regular files and read 118 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-loaded-effects-20261012-05/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-05/compiled/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-05/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-05/compiled/inflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-05/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-05/compiled/effect-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-05/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-05/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

17 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-loaded-effects-20261012-05.tar.gz.001.csv](rt-loaded-effects-20261012-05.tar.gz.001.csv).
