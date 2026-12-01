# rt-registered-layout-handoff-retention-20261013-01

Recorded 2026-10-10 from `results/rt-registered-layout-handoff-retention-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/registered-handoff-analysis.md](../../archive/experiments/rt-component-runtime/registered-handoff-analysis.md):

> Earlier passing pairs `results/rt-registered-layout-handoff-20261013-01/` and
> `results/rt-registered-layout-handoff-retention-20261013-01/` establish the same
> private lifecycle, but their two added cycles followed completion of the
> 128-request workload. They are retained separately and do not establish workload
> synchronization for those cycles. Inspection of that execution window led to
> the two additional producer requests. A C++ preflight also caught a missing
> `std::cin` declaration; the controller uses its existing stdio input interface.

Recorded command/input/tool observations:

- `rt-registered-layout-handoff-retention-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)
- `rt-registered-layout-handoff-retention-20261013-01/entry2-ir.log.gz`: !83 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-registered-layout-handoff-retention-20261013-01/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-registered-layout-handoff-retention-20261013-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-registered-layout-handoff-retention-20261013-01/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-registered-layout-handoff-retention-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-registered-layout-handoff-retention-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/wo
- `rt-registered-layout-handoff-retention-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-layout-handoff-retention-20261013-01/wo
- `rt-registered-layout-handoff-retention-20261013-01/native/child-5-verifier.log.gz`: processed 1013 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0
- `rt-registered-layout-handoff-retention-20261013-01/native/child-7-verifier.log.gz`: stack depth 24+0+0+0
- `rt-registered-layout-handoff-retention-20261013-01/native/child-7-verifier.log.gz`: processed 1013 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 246 regular files and read 168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-registered-layout-handoff-retention-20261013-01/compiled/retention.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-layout-handoff-retention-20261013-01/compiled/registered-handoff.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-layout-handoff-retention-20261013-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-layout-handoff-retention-20261013-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-layout-handoff-retention-20261013-01/compiled/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-layout-handoff-retention-20261013-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-layout-handoff-retention-20261013-01/compiled/registered-input-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-layout-handoff-retention-20261013-01/compiled/registered-inputs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

43 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-registered-layout-handoff-retention-20261013-01.001.csv](rt-registered-layout-handoff-retention-20261013-01.001.csv), [rt-registered-layout-handoff-retention-20261013-01.002.csv](rt-registered-layout-handoff-retention-20261013-01.002.csv), [rt-registered-layout-handoff-retention-20261013-01.003.csv](rt-registered-layout-handoff-retention-20261013-01.003.csv).
