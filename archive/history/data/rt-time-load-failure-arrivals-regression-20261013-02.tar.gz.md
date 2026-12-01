# rt-time-load-failure-arrivals-regression-20261013-02.tar.gz

Recorded 2026-10-10 from `results/rt-time-load-failure-arrivals-regression-20261013-02.tar.gz`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/time-load-failure-analysis.md](../../archive/experiments/rt-component-runtime/time-load-failure-analysis.md):

> - rt-time-load-failure-20261013-01:
>   separate native/eBPF guests pass with zero control/workload errors. Each has
>   eight stock rejected loads, nine successful loads/publications/closes,
>   160 original source calls, eight held calls and eight accepted/deferred/
>   completed/acknowledged FIFO operations. The preceding 237 expected lifecycle
>   refusals, eight partial rollbacks and four reverse refusals remain unchanged;
>   rejected loads are counted separately. Final completed value -99/999999999
>   survives removal of both code versions.
> - rt-time-load-failure-arrivals-regression-20261013-01:
>   host-only failure before compilation/KVM because WK retired
>   `184705Z/units/6180.bc.gz`. The traceback and source snapshots remain compressed.
>   Its empty work archive has zero file members; expanded retirement occurs only
>   after this evidence is pushed.
> - rt-time-load-failure-arrivals-regression-20261013-02:
>   the runner now defaults to the preceding RT run's compressed selected IR.
>   Its decompressed 11,404 bytes equal the captured WK input exactly, SHA256
>   `6bfa3475616ac48039068cb6891eb09c2550732980462aaad3d8b92a2fd9712b`.
>   Both fresh preceding-arrival guests pass; all nine histories and all five
>   executable sections equal `rt-time-arrivals-20261013-02`. No new cohort is
>   substituted. The existing input-lifetime lesson
>   records this recurrenc [context excerpt ends]

Recorded command/input/tool observations:

- `rt-time-load-failure-arrivals-regression-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !62, splitDebugInlining: false, nameTableKind: None)
- `rt-time-load-failure-arrivals-regression-20261013-02/entry2-ir.log.gz`: !88 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-time-load-failure-arrivals-regression-20261013-02/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-time-load-failure-arrivals-regression-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-time-load-failure-arrivals-regression-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-2026
- `rt-time-load-failure-arrivals-regression-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-load-failure-arrivals-regression-2026
- `rt-time-load-failure-arrivals-regression-20261013-02/native/component-8-verifier.log.gz`: processed 1573 insns (limit 1000000) max_states_per_insn 4 total_states 82 peak_states 209 mark_read 0
- `rt-time-load-failure-arrivals-regression-20261013-02/native/component-5-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0
- `rt-time-load-failure-arrivals-regression-20261013-02/native/component-1-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 259 regular files and read 176 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-time-load-failure-arrivals-regression-20261013-02/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-load-failure-arrivals-regression-20261013-02/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-load-failure-arrivals-regression-20261013-02/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-load-failure-arrivals-regression-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-load-failure-arrivals-regression-20261013-02/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-load-failure-arrivals-regression-20261013-02/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-load-failure-arrivals-regression-20261013-02/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-load-failure-arrivals-regression-20261013-02/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

26 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-time-load-failure-arrivals-regression-20261013-02.tar.gz.001.csv](rt-time-load-failure-arrivals-regression-20261013-02.tar.gz.001.csv).
