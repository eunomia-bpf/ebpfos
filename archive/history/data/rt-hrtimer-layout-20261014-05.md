# rt-hrtimer-layout-20261014-05

Recorded 2026-10-10 from `results/rt-hrtimer-layout-20261014-05`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md](../../archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md):

> - `results/rt-hrtimer-layout-20261014-01/`: no guest. The original generator
>   refuses a numeric anonymous union beside a pointer. The first repaired
>   walk then emits illegal assignments to const fields. Both exact diagnostics,
>   generator versions and emitted C are retained.
> - `results/rt-hrtimer-layout-20261014-02/`: no guest. Complete migration emission
>   exceeds the unchanged BPF stack limit; preflight and small copy subprograms
>   repair value liveness.
> - `results/rt-hrtimer-layout-20261014-03/`: no guest. A component merely declares
>   its external owned storage, so ELF linking finds no BTF global definition.
>   Real per-component map definitions fix preparation. A pre-build anonymous
>   union-anchor correction and its actual tool source are separately retained.
> - `results/rt-hrtimer-layout-20261014-04/`: one native guest executes all 152
>   requests. The first attempted external next-timer injection is NULL for an
>   empty queue and correctly migrates; the test's expected refusal is wrong.
>   Its two diagnostic failures remain in the verdict. The corrected injection
>   uses the other allocation's always-present timer/base link.
> - `results/rt-hrtimer-layout-20261014-05/`: the corrected native guest passes.
>   The compiled manager rejects after 2,906 processed instructions: moving the
>   NULL checks solely into validation cannot establish a non-NULL target in
>   its caller before the reserved-field store. It executes no compiled timer
>   entry. The final generator restores public-root checks.
> - Final `-06` rebuilds the generator, migration, complete manager and native
>   control,  [context excerpt ends]

Recorded command/input/tool observations:

- `rt-hrtimer-layout-20261014-05/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !303, splitDebugInlining: false, nameTableKind: None)
- `rt-hrtimer-layout-20261014-05/entry2-ir.log.gz`: !330 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-hrtimer-layout-20261014-05/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !303, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-hrtimer-layout-20261014-05/compiled/control.log.gz`: libbpf: prog 'rt_runtime_manager': BPF program load failed: -EACCES
- `rt-hrtimer-layout-20261014-05/compiled/control.log.gz`: libbpf: prog 'rt_runtime_manager': failed to load: -EACCES
- `rt-hrtimer-layout-20261014-05/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-hrtimer-layout-20261014-05/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-
- `rt-hrtimer-layout-20261014-05/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-
- `rt-hrtimer-layout-20261014-05/native/component-8-verifier.log.gz`: processed 649175 insns (limit 1000000) max_states_per_insn 57 total_states 11580 peak_states 1178 mark_read 0
- `rt-hrtimer-layout-20261014-05/native/component-5-verifier.log.gz`: processed 648726 insns (limit 1000000) max_states_per_insn 58 total_states 11571 peak_states 1154 mark_read 0
- `rt-hrtimer-layout-20261014-05/native/component-1-verifier.log.gz`: processed 648726 insns (limit 1000000) max_states_per_insn 58 total_states 11571 peak_states 1154 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 270 regular files and read 175 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-hrtimer-layout-20261014-05/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-05/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-05/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-05/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-05/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-05/native/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-05/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-05/native/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-hrtimer-layout-20261014-05.001.csv](rt-hrtimer-layout-20261014-05.001.csv).
