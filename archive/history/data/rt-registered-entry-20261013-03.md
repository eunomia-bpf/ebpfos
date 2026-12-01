# rt-registered-entry-20261013-03

Recorded 2026-10-10 from `results/rt-registered-entry-20261013-03`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/registered-entry-analysis.md](../../archive/experiments/rt-component-runtime/registered-entry-analysis.md):

> Final primary pair holds eight
> entry attempts before they acquire any target. Every resumed attempt selects
> the newly published target and matching registration and reserves that version.
> Duplicate entry refuses and preserves the reservation/selection. A ticket from
> the preceding trial cannot enter the new reservation. With the entry still
> pending, the runtime closes admission: fresh registered arrival defers, the
> current drain reports its pending holder, and current removal refuses before
> changing the ledger or closing the actual descriptor. The already reserved
> entry executes while admission stays closed. Only after its actual return does
> its execution slot clear; reopening retains the same registration. Old code
> then retires through the existing complete scan/removal path.

Recorded command/input/tool observations:

- `rt-registered-entry-20261013-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)
- `rt-registered-entry-20261013-03/entry2-ir.log.gz`: !83 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-registered-entry-20261013-03/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-registered-entry-20261013-03/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-registered-entry-20261013-03/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-registered-entry-20261013-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-registered-entry-20261013-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-registered-entry-20261013-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-registered-entry-20261013-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-ent
- `rt-registered-entry-20261013-03/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-ent
- `rt-registered-entry-20261013-03/native/child-5-verifier.log.gz`: processed 1013 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0
- `rt-registered-entry-20261013-03/native/child-7-verifier.log.gz`: stack depth 24+0+0+0
- `rt-registered-entry-20261013-03/native/child-7-verifier.log.gz`: processed 1013 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 214 regular files and read 143 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-registered-entry-20261013-03/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-entry-20261013-03/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-entry-20261013-03/compiled/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-entry-20261013-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-entry-20261013-03/compiled/registered.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-entry-20261013-03/compiled/inflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-entry-20261013-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-registered-entry-20261013-03/compiled/registered-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

27 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-registered-entry-20261013-03.001.csv](rt-registered-entry-20261013-03.001.csv), [rt-registered-entry-20261013-03.002.csv](rt-registered-entry-20261013-03.002.csv).
