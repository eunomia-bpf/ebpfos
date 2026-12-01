# rt-hrtimer-group-20261014-05

Recorded 2026-10-10 from `results/rt-hrtimer-group-20261014-05`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/hrtimer-group-analysis.md](../../archive/experiments/rt-component-runtime/hrtimer-group-analysis.md):

> Attempt `results/rt-hrtimer-group-20261014-05/` completes source verification
> at 648,726 processed instructions but returns ENOSPC without a program handle:
> its rotating level-two diagnostic output fills exactly 16,777,215 bytes of a
> 16 MiB buffer. That truncated log is retained and no timer request executes.
> The final controller requests compact level-one output, retaining the final global
> success name and verifier statistics. Earlier global success names are
> popped by level-one logging; the full-log attempt retains one reader and both
> scalar names for version one. Final CSVs count only the names actually visible
> in each log, not assumed missing successes. BPF instructions remain unchanged. A host
> review also splits two C++ auto declarations before this attempt's context-tool
> build; both initial/final source snapshots and the correction record remain.

Recorded command/input/tool observations:

- `rt-hrtimer-group-20261014-05/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !295, splitDebugInlining: false, nameTableKind: None)
- `rt-hrtimer-group-20261014-05/entry2-ir.log.gz`: !322 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-hrtimer-group-20261014-05/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !295, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-hrtimer-group-20261014-05/failure.log.gz`: AssertionError: ('native', 'control.rc')
- `rt-hrtimer-group-20261014-05/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-hrtimer-group-20261014-05/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-hrtimer-group-20261014-05/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/wor
- `rt-hrtimer-group-20261014-05/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-05/wor
- `rt-hrtimer-group-20261014-05/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-hrtimer-group-20261014-05/native/component-0-verifier.log.gz`: processed 648726 insns (limit 1000000) max_states_per_insn 58 total_states 11571 peak_states 1154 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 219 regular files and read 144 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-hrtimer-group-20261014-05/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-hrtimer-group-20261014-05.001.csv](rt-hrtimer-group-20261014-05.001.csv).
