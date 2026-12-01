# rt-time-prepared-abort-load-regression-20261013-01

Recorded 2026-10-10 from `results/rt-time-prepared-abort-load-regression-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/time-prepared-abort-analysis.md](../../archive/experiments/rt-component-runtime/time-prepared-abort-analysis.md):

> - rt-time-prepared-abort-20261013-01:
>   native/eBPF guests both return zero for control and workload. Each loads and
>   closes seventeen distinct programs, publishes nine times, discards eight
>   prepared candidates and reopens eight old entries with an active holder.
>   All 160 original source calls and eight held entries complete. Eight accepted
>   FIFO operations undergo sixteen pre-execution deferrals, then eight source
>   executions, completions and acknowledgements. The workflow has 333 expected
>   lifecycle refusals plus eight separately counted stock rejected loads, eight
>   partial-publication rollbacks, four refused reverse copies and nine refused
>   inverse removals. Final -99/999999999 survives code removal.
> - rt-time-prepared-abort-load-regression-20261013-01:
>   fresh preceding failed-load native/eBPF guests both pass. All eleven histories
>   and five executable sections equal `rt-time-load-failure-20261013-01`, retaining
>   its nine loads/closes/publications, 237 lifecycle refusals and eight deferrals.

Recorded command/input/tool observations:

- `rt-time-prepared-abort-load-regression-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !62, splitDebugInlining: false, nameTableKind: None)
- `rt-time-prepared-abort-load-regression-20261013-01/entry2-ir.log.gz`: !88 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-time-prepared-abort-load-regression-20261013-01/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-time-prepared-abort-load-regression-20261013-01/context.json.gz`: load_failure=true
- `rt-time-prepared-abort-load-regression-20261013-01/build-control.log.gz`: {"argv": ["clang++-18", "-O2", "-Wall", "-Wextra", "-Werror", "-static", "-pthread", "-Wl,--gc-sections", "-I", "/workspaces/repository/archive/experiments/rt-component-runtime", "-DRT_OWNER_EFFECTS", "-DRT_OWNER_MIGRATION", "-DRT_TIME_LAYOUT", "-DRT_OWNER_ARRIVALS", "-DRT_TIME_LOAD_FAILURE", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/archive/experiments/rt-component-runtime/time_control.cpp", "/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/load-native.o", "/workspaces/repository/results/rt-time-prepared-abort-load-regression-2
- `rt-time-prepared-abort-load-regression-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-time-prepared-abort-load-regression-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/wo
- `rt-time-prepared-abort-load-regression-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-prepared-abort-load-regression-20261013-01/wo
- `rt-time-prepared-abort-load-regression-20261013-01/native/rejected-1-verifier.log.gz`: processed 1 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-time-prepared-abort-load-regression-20261013-01/native/rejected-2-verifier.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-time-prepared-abort-load-regression-20261013-01/native/rejected-3-verifier.log.gz`: processed 1 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 282 regular files and read 198 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-time-prepared-abort-load-regression-20261013-01/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-prepared-abort-load-regression-20261013-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-prepared-abort-load-regression-20261013-01/compiled/load-failures.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-prepared-abort-load-regression-20261013-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-prepared-abort-load-regression-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-prepared-abort-load-regression-20261013-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-prepared-abort-load-regression-20261013-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-prepared-abort-load-regression-20261013-01/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

32 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-time-prepared-abort-load-regression-20261013-01.001.csv](rt-time-prepared-abort-load-regression-20261013-01.001.csv).
