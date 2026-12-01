# rt-bootstrap-ledger-20261014-02

Recorded 2026-10-10 from `results/rt-bootstrap-ledger-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/bootstrap-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/bootstrap-analysis.md):

> Final raw: `results/rt-bootstrap-ledger-20261014-02/`. Under the same shortage,
> compiled activation returns EMFILE after its first registration. Compiled
> recovery synchronously removes/closes that prefix. Readback
> shows ABSENT, epoch0, applied0, retained failure-24 and all six bindings EMPTY
> with zero link/program descriptors. The first binding retains epoch1. A real
> descriptor duplication succeeds once and the next returns EMFILE, confirming
> the inverse restored exactly the one available slot. Only the test's owned
> filler descriptors are then closed and the original limit restored.

Recorded command/input/tool observations:

- `rt-bootstrap-ledger-20261014-02/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !344, globals: !828, splitDebugInlining: false, nameTableKind: None)
- `rt-bootstrap-ledger-20261014-02/component2-ir.log.gz`: !871 = distinct !DICompileUnit(language: DW_LANG_C11, file: !872, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !873, retainedTypes: !1426, globals: !5866, splitDebugInlining: false, nameTableKind: None)
- `rt-bootstrap-ledger-20261014-02/component2-ir.log.gz`: !5871 = distinct !DICompileUnit(language: DW_LANG_C11, file: !5872, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !5873, retainedTypes: !6725, globals: !401, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-bootstrap-ledger-20261014-02/component2-ir.log.gz`: !1373 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-bootstrap-ledger-20261014-02/component2-ir.log.gz`: !1374 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-bootstrap-ledger-20261014-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspa
- `rt-bootstrap-ledger-20261014-02/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-bootstrap-ledger-20261014-02/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-bootstrap-ledger-20261014-02/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-bootstrap-ledger-20261014-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-bootstrap-ledger-20261014-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-bootstrap-ledger-20261014-02/native/native-pelt-observer-verifier.log.gz`: processed 57 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 185 regular files and read 129 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-bootstrap-ledger-20261014-02/compiled/final-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-bootstrap-ledger-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-bootstrap-ledger-20261014-02/compiled/counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-bootstrap-ledger-20261014-02/compiled/exec-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-bootstrap-ledger-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-bootstrap-ledger-20261014-02/compiled/operations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-bootstrap-ledger-20261014-02/compiled/pelt-replay.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-bootstrap-ledger-20261014-02/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

25 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-bootstrap-ledger-20261014-02.001.csv](rt-bootstrap-ledger-20261014-02.001.csv).
