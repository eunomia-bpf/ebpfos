# rt-time-effects-regression-20261013-01

Recorded 2026-10-10 from `results/rt-time-effects-regression-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/time-effects-analysis.md](../../archive/experiments/rt-component-runtime/time-effects-analysis.md):

> - rt-time-effects-20261013-01:
>   first passing native/eBPF pair.
> - rt-time-effects-20261013-02:
>   observation-enabled native guest returns 12 with 152 diagnostic failures.
>   The observer incorrectly expects a completed slot to retain its version,
>   whereas `execution_change` deliberately clears it. All 152 source calls and
>   the four complete source/owner/hold/effect streams match the first passing
>   native guest. The compiled guest was not launched.
> - rt-time-effects-20261013-03:
>   corrected observer requires the cleared slot and independently validates
>   the live registration. Native/eBPF pair passes with identical preceding five
>   histories; all five runtime/component executable sections are unchanged
>   across the observer correction.
> - rt-time-effects-regression-20261013-01:
>   fresh preceding time test without the ledger option. Its four complete
>   histories and five executable sections match the retained preceding run,
>   with 144 source calls and zero failures in both guests.

Recorded command/input/tool observations:

- `rt-time-effects-regression-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !52, splitDebugInlining: false, nameTableKind: None)
- `rt-time-effects-regression-20261013-01/entry2-ir.log.gz`: !78 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-time-effects-regression-20261013-01/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-time-effects-regression-20261013-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-time-effects-regression-20261013-01/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-time-effects-regression-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-time-effects-regression-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-time-effects-regression-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-effects-regression-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-time-effects-regression-20261013-01/native/component-8-verifier.log.gz`: processed 1573 insns (limit 1000000) max_states_per_insn 4 total_states 82 peak_states 209 mark_read 0
- `rt-time-effects-regression-20261013-01/native/component-5-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0
- `rt-time-effects-regression-20261013-01/native/component-1-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 193 regular files and read 138 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-time-effects-regression-20261013-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-effects-regression-20261013-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-effects-regression-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-effects-regression-20261013-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-effects-regression-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-effects-regression-20261013-01/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-effects-regression-20261013-01/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-effects-regression-20261013-01/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-time-effects-regression-20261013-01.001.csv](rt-time-effects-regression-20261013-01.001.csv).
