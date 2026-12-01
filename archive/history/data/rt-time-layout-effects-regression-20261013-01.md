# rt-time-layout-effects-regression-20261013-01

Recorded 2026-10-10 from `results/rt-time-layout-effects-regression-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/time-layout-analysis.md](../../archive/experiments/rt-component-runtime/time-layout-analysis.md):

> - rt-time-layout-20261013-01
>   stops at host C++ controller compilation on misplaced preprocessor directives.
>   No KVM guest runs. Formatting is corrected before the following run. Its
>   expanded work archive is byte-verified for **126** files and the duplicate
>   is removed only after this analysis/extracts are pushed.
> - rt-time-layout-20261013-02
>   is the first passing native/eBPF layout pair.
> - rt-time-layout-20261013-03
>   adds known inactive byte patterns and copy/closed-entry timings. Both guests
>   pass. The publication timer also includes one layout timing CSV append; that
>   broader interval is retained and explicitly labelled in the context extract.
> - rt-time-layout-20261013-04
>   captures publication completion before writing its timing row. Both guests
>   pass, including the byte-pattern destination controls. All five emitted
>   runtime/provider/component executable sections remain unchanged across the
>   successful layout runs, as do the complete six non-migration histories.
> - rt-time-layout-effects-regression-20261013-01
>   reruns the preceding entry-ledger mode. Both guests pass with the same 152
>   original calls, all six complete histories and all five executable sections
>   unchanged from `rt-time-effects-20261013-03`.

Recorded command/input/tool observations:

- `rt-time-layout-effects-regression-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !52, splitDebugInlining: false, nameTableKind: None)
- `rt-time-layout-effects-regression-20261013-01/entry2-ir.log.gz`: !78 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-time-layout-effects-regression-20261013-01/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-time-layout-effects-regression-20261013-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-time-layout-effects-regression-20261013-01/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-time-layout-effects-regression-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-time-layout-effects-regression-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/identities.so
- `rt-time-layout-effects-regression-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-effects-regression-20261013-01/work/compiler/identities.so
- `rt-time-layout-effects-regression-20261013-01/native/component-8-verifier.log.gz`: processed 1573 insns (limit 1000000) max_states_per_insn 4 total_states 82 peak_states 209 mark_read 0
- `rt-time-layout-effects-regression-20261013-01/native/component-5-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0
- `rt-time-layout-effects-regression-20261013-01/native/component-1-verifier.log.gz`: processed 1572 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 247 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 213 regular files and read 150 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-time-layout-effects-regression-20261013-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-layout-effects-regression-20261013-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-layout-effects-regression-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-layout-effects-regression-20261013-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-layout-effects-regression-20261013-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-layout-effects-regression-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-layout-effects-regression-20261013-01/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-time-layout-effects-regression-20261013-01/compiled/entries.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-time-layout-effects-regression-20261013-01.001.csv](rt-time-layout-effects-regression-20261013-01.001.csv).
