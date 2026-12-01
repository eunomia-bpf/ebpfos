# rt-wheel-layout-regression-20261013-02

Recorded 2026-10-10 from `results/rt-wheel-layout-regression-20261013-02`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/wheel-layout-analysis.md](../../archive/experiments/rt-component-runtime/wheel-layout-analysis.md):

> The first successful pair and regression pair remain in
> `results/rt-wheel-layout-20261013-02` and
> `results/rt-wheel-layout-regression-20261013-02`. Their native wrapper build
> warned about redefining the externally renamed owned symbol; a dedicated
> `RT_WHEEL_OWNED` macro removes that warning. One blank line's trailing spaces
> were also removed. Fresh final pairs retain unchanged complete histories and
> all five layout executables, while the preceding wheel's five executables and
> six complete histories still match its retained baseline. Final C/C++ snapshots
> match the committed source. Eight guests pass in total; no failed guest is
> omitted. Two initial host attempts (`rt-wheel-layout-20261013-01` and
> `rt-wheel-layout-regression-20261013-01`) reference a nonexistent
> `source-input.bc.gz` in the earlier failed wheel run and stop before any
> compilation or KVM; reruns use the retained successful selection. Their original
> failures and snapshots remain compressed. Attempts.

Recorded command/input/tool observations:

- `rt-wheel-layout-regression-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !28, splitDebugInlining: false, nameTableKind: None)
- `rt-wheel-layout-regression-20261013-02/entry2-ir.log.gz`: !54 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-wheel-layout-regression-20261013-02/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-wheel-layout-regression-20261013-02/context.json.gz`: load_failure=false
- `rt-wheel-layout-regression-20261013-02/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-wheel-layout-regression-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-wheel-layout-regression-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-wheel-layout-regression-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-layout-regression-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-wheel-layout-regression-20261013-02/native/component-8-verifier.log.gz`: processed 1638 insns (limit 1000000) max_states_per_insn 4 total_states 89 peak_states 209 mark_read 0
- `rt-wheel-layout-regression-20261013-02/native/component-5-verifier.log.gz`: processed 1637 insns (limit 1000000) max_states_per_insn 4 total_states 128 peak_states 247 mark_read 0
- `rt-wheel-layout-regression-20261013-02/native/component-1-verifier.log.gz`: processed 1637 insns (limit 1000000) max_states_per_insn 4 total_states 128 peak_states 247 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 222 regular files and read 153 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-wheel-layout-regression-20261013-02/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-02/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-02/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-02/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-02/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-layout-regression-20261013-02/compiled/entries.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-wheel-layout-regression-20261013-02.001.csv](rt-wheel-layout-regression-20261013-02.001.csv).
