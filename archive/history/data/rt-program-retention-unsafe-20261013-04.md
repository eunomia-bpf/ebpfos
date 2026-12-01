# rt-program-retention-unsafe-20261013-04

Recorded 2026-10-10 from `results/rt-program-retention-unsafe-20261013-04`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/program-retention-analysis.md](../../archive/experiments/rt-component-runtime/program-retention-analysis.md):

> Old-wrapper KVM reproduces
> old token 15 interfering with new token 17 in both separate guests. Abort
> finishes its core journal work and releases the writer, then holds before
> storing the registration journal/state. A competing abort returns `-ESTALE` but
> still retains that terminal result, marking the candidate prepared. A fresh
> journal and drain let a new migration begin. Releasing the old invocation copies
> the newer journal and marks its actively migrating reference prepared. The new
> copy refuses with `-ESTALE`; the cursor remains copying and the writer stays
> odd. Both complete object layouts and the newer transaction remain unchanged.
> The problem is the registration disposition, not loss of source data. Both
> controllers return the expected diagnostic status 12, and the stopped BusyBox
> workloads return 143. Each has already completed two original source calls.
> Five complete records retain the sequence.

Recorded command/input/tool observations:

- `rt-program-retention-unsafe-20261013-04/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)
- `rt-program-retention-unsafe-20261013-04/entry2-ir.log.gz`: !83 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-program-retention-unsafe-20261013-04/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-program-retention-unsafe-20261013-04/orchestration.log.gz`: old_token,new_token,old_result,new_copy,phase,reference_state,writer_odd,source_calls,failures
- `rt-program-retention-unsafe-20261013-04/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-program-retention-unsafe-20261013-04/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-program-retention-unsafe-20261013-04/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/identities.so", "-load-pass-plugin=/workspa
- `rt-program-retention-unsafe-20261013-04/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-04/work/compiler/identities.so", "-load-pass-plugin=/workspa
- `rt-program-retention-unsafe-20261013-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-program-retention-unsafe-20261013-04/native/child-1-verifier.log.gz`: stack depth 24+0+0+0
- `rt-program-retention-unsafe-20261013-04/native/child-1-verifier.log.gz`: processed 757 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 189 regular files and read 120 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-program-retention-unsafe-20261013-04/compiled/retention.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-retention-unsafe-20261013-04/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-retention-unsafe-20261013-04/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-retention-unsafe-20261013-04/compiled/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-retention-unsafe-20261013-04/compiled/inflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-retention-unsafe-20261013-04/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-retention-unsafe-20261013-04/compiled/retention-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-program-retention-unsafe-20261013-04/compiled/retention-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

17 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-program-retention-unsafe-20261013-04.001.csv](rt-program-retention-unsafe-20261013-04.001.csv).
