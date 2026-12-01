# rt-fair-layout-20261014-03

Recorded 2026-10-10 from `results/rt-fair-layout-20261014-03`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/fair-layout-analysis.md](../../archive/experiments/rt-component-runtime/fair-layout-analysis.md):

> Final raw `results/rt-fair-layout-20261014-03/` contains the passing layout
> pair. Each guest completes 152 requests and 152 calls per original member,
> nine loads/publications/closes, 24 migrations, eight held calls, eight
> cancellations with old-version progress, eight external-reference refusals,
> four reverse-default refusals, eight partial-registration rollbacks and 117
> expected refusals, with zero failures. All 118 owner/migration observations
> and five complete differential histories match. Fifty-six complete-record
> checks per guest verify source preservation or refusal before stores; the
> 640-byte retained state also matches across copies and separate guests after
> normalizing only the current-entity address.

Recorded command/input/tool observations:

- `rt-fair-layout-20261014-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !283, splitDebugInlining: false, nameTableKind: None)
- `rt-fair-layout-20261014-03/entry2-ir.log.gz`: !310 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-fair-layout-20261014-03/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !283, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-fair-layout-20261014-03/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-fair-layout-20261014-03/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-fair-layout-20261014-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-fair-layout-20261014-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-fair-layout-20261014-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-fair-layout-20261014-03/host-generator-tool-comparison.json.gz`: reason=The preceding tool build overlapped generator edits; host controls must exercise the final executed generator.
- `rt-fair-layout-20261014-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-03/work/compiler/r
- `rt-fair-layout-20261014-03/native/component-5-verifier.log.gz`: processed 2282 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 231 mark_read 0
- `rt-fair-layout-20261014-03/native/component-1-verifier.log.gz`: arg#0 type tag is not supported in static functions
- `rt-fair-layout-20261014-03/native/component-1-verifier.log.gz`: processed 2282 insns (limit 1000000) max_states_per_insn 4 total_states 120 peak_states 231 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 282 regular files and read 193 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-fair-layout-20261014-03/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fair-layout-20261014-03/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fair-layout-20261014-03/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fair-layout-20261014-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fair-layout-20261014-03/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fair-layout-20261014-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fair-layout-20261014-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-fair-layout-20261014-03/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-fair-layout-20261014-03.001.csv](rt-fair-layout-20261014-03.001.csv).
