# rt-racing-response-20261013-02

Recorded 2026-10-10 from `results/rt-racing-response-20261013-02`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/racing-arrivals-analysis.md](../../archive/experiments/rt-component-runtime/racing-arrivals-analysis.md):

> `results/rt-racing-response-20261013-02/` extends that diagnostic to actual
> claims. After the copied cancellation, the controller reopens the unchanged old
> graph and tries both claims using the captured shared reply. Each guest reports
> one stale dispatch: `-ESTALE`, still waiting, no execution reservation. The
> matching ticket claims its own record and holds a pending reservation. No
> incorrectly claimed source body executes. Both diagnostics intentionally exit
> 12; terminating the still-running workload producer produces cleanup exit 143.
> Their zero failure counts mean the expected counterexample was observed, not
> that either workload completed.

Recorded command/input/tool observations:

- `rt-racing-response-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)
- `rt-racing-response-20261013-02/entry2-ir.log.gz`: !125 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-racing-response-20261013-02/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-racing-response-20261013-02/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-racing-response-20261013-02/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-racing-response-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-racing-response-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-racing-response-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-racing-response-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-202
- `rt-racing-response-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-racing-response-202
- `rt-racing-response-20261013-02/native/entry-99-1-loaded-1.log.gz`: processed 1055 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-racing-response-20261013-02/native/entry-99-0-loaded-0.log.gz`: processed 1055 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-racing-response-20261013-02/native/entry-0-0-loaded-3.log.gz`: processed 1057 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 219 regular files and read 142 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-racing-response-20261013-02/compiled/offers.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-response-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-response-20261013-02/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-response-20261013-02/compiled/sets.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-response-20261013-02/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-response-20261013-02/compiled/concurrent.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-response-20261013-02/compiled/arrivals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-racing-response-20261013-02/compiled/state.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

23 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-racing-response-20261013-02.001.csv](rt-racing-response-20261013-02.001.csv).
