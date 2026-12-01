# rt-chacha-group-20261014-05

Recorded 2026-10-10 from `results/rt-chacha-group-20261014-05`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/chacha-group-analysis.md](../../archive/experiments/rt-component-runtime/chacha-group-analysis.md):

> - `results/rt-chacha-select-20261014-01/`: two-body prepared selection only.
> - `results/rt-chacha-group-20261014-01/`: host linking correctly refuses
>   ambiguous `chacha_state`. The wrapper omitted Linux's `u32` typedef layer.
>   Matching the original declaration repairs the type description without
>   changing the BTF comparison.
> - `results/rt-chacha-group-20261014-02/`: typed linking passes, then C++ rejects
>   an unqualified struct name hidden by its global declaration. Explicit
>   `struct` tags repair the controller; no guest runs.
> - `results/rt-chacha-group-20261014-03/`: one native-oracle guest attempts its
>   first real BPF load, before source execution. The syscall returns `ENOSPC`
>   with a rotated 16 MiB diagnostic ending in **1,000,001 processed instructions,
>   limit 1,000,000**. The compiler had exposed unrestricted global round-count
>   checks. No differential execution or switch is claimed for this attempt.
> - `results/rt-chacha-group-20261014-04/`: one native guest attempts the first
>   static-context load and reaches the same terminal verifier limit before
>   execution. Emitted IR retains the unchecked second scalar reload. It is
>   repaired by capturing and validating the operation scalar once.
> - `results/rt-chacha-group-20261014-05/`: final caller-context build and separate
>   native/eBPF differential. Final counts and timings are extracted below.

Recorded command/input/tool observations:

- `rt-chacha-group-20261014-05/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !57, splitDebugInlining: false, nameTableKind: None)
- `rt-chacha-group-20261014-05/entry2-ir.log.gz`: !84 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-chacha-group-20261014-05/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !57, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-chacha-group-20261014-05/summary.json.gz`: results[0].failures=0
- `rt-chacha-group-20261014-05/summary.json.gz`: results[1].failures=0
- `rt-chacha-group-20261014-05/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-chacha-group-20261014-05/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-chacha-group-20261014-05/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-chacha-group-20261014-05/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/comp
- `rt-chacha-group-20261014-05/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-chacha-group-20261014-05/work/comp
- `rt-chacha-group-20261014-05/native/component-5-verifier.log.gz`: processed 14013 insns (limit 1000000) max_states_per_insn 4 total_states 239 peak_states 350 mark_read 0
- `rt-chacha-group-20261014-05/native/component-1-verifier.log.gz`: arg#0 type tag is not supported in static functions
- `rt-chacha-group-20261014-05/native/component-1-verifier.log.gz`: processed 14013 insns (limit 1000000) max_states_per_insn 4 total_states 239 peak_states 350 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 238 regular files and read 167 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-chacha-group-20261014-05/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-chacha-group-20261014-05/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-chacha-group-20261014-05/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-chacha-group-20261014-05/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-chacha-group-20261014-05/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-chacha-group-20261014-05/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-chacha-group-20261014-05/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-chacha-group-20261014-05/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-chacha-group-20261014-05.001.csv](rt-chacha-group-20261014-05.001.csv).
