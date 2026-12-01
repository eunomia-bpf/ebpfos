# rt-time-arrivals-20261013-02

Recorded 2026-10-10 from `results/rt-time-arrivals-20261013-02`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/time-arrivals-analysis.md](../../archive/experiments/rt-component-runtime/time-arrivals-analysis.md):

> - rt-time-arrivals-20261013-01:
>   native guest completes all 160 source calls and eight accepted requests, but
>   returns 12 with eight controller failures. The new pending-input deferral
>   schedule already closes admission; the inherited layout schedule closes it
>   again and expects zero. The runtime correctly returns `EALREADY`. The
>   compiled guest is never launched, and the producer is stopped after the
>   failed control verdict (`workload.rc=143`).
> - rt-time-arrivals-20261013-02:
>   removing only that redundant arrival-mode command repairs the controller.
>   Native/eBPF guests both return zero, including the workload. All five
>   runtime/provider/component executable sections are unchanged by the
>   correction, and the complete 160-row native source stream matches the failed
>   attempt. Removing a writer command changes generations and tokens, so the
>   failure's input history comparison is explicitly projected: generation,
>   acceptance/claim tickets, registration incarnations and positive token
>   results are normalized; actual operation/arguments, errors, states, selected
>   targets, values and multiplicity are retained. Fresh native/eBPF comparisons
>   use complete streams.
> - rt-time-arrivals-layout-regression-20261013-01:
>   fresh native/eBPF preceding layout test without arrival mode. Both pass;
>   seven full histories and all five executable sections remain identical to
>   `rt-time-layout-20261013-04`, including its fina [context excerpt ends]

Recorded command/input/tool observations:

- `rt-time-arrivals-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !62, splitDebugInlining: false, nameTableKind: None)
- `rt-time-arrivals-20261013-02/entry2-ir.log.gz`: !88 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-time-arrivals-20261013-02/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-time-arrivals-20261013-02/extract-initial.log.gz`: Initial host extraction stopped because the failed native attempt had not yet been archived. retained_work_members expects work.tar.gz or an outer archive; there was no results/rt-time-arrivals-20261013-01.tar.gz. Archive all failed work and byte-verify it; execution is unchanged.
- `rt-time-arrivals-20261013-02/extract-projection.log.gz`: Second host extraction stopped because the failure-history projection retained positive acceptance/claim return values after removing the redundant writer command changed their generations. Normalize positive result tokens in this explicitly projected failure comparison; retain all negative errors, source operation/arguments/state, targets, multiplicity and values. Fresh native/eBPF streams are still compared completely. No KVM or runtime change.
- `rt-time-arrivals-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-time-arrivals-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-time-arrivals-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-time-arrivals-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/wor
- `rt-time-arrivals-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-arrivals-20261013-02/wor
- `rt-time-arrivals-20261013-02/native/component-8-verifier.log.gz`: processed 1573 insns (limit 1000000) max_states_per_insn 4 total_states 82 peak_states 209 mark_read 0
- `rt-time-arrivals-20261013-02/native/component-5-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0
- `rt-time-arrivals-20261013-02/native/component-1-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 261 regular files and read 178 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-time-arrivals-20261013-02/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-arrivals-20261013-02/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-arrivals-20261013-02/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-arrivals-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-arrivals-20261013-02/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-arrivals-20261013-02/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-arrivals-20261013-02/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-arrivals-20261013-02/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

26 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-time-arrivals-20261013-02.001.csv](rt-time-arrivals-20261013-02.001.csv).
