# sch-nonnull-transport-20261016-01

Recorded 2026-10-10 from `results/sch-nonnull-transport-20261016-01`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sch-file-link/nonnull-fields-20261016/analysis.md](../../archive/experiments/sch-file-link/nonnull-fields-20261016/analysis.md):

> **Scheduler232/827 linked (+1),274 bindings together.** Core90/331,
> fair24/87, rt5/42, deadline17/76. New entry: `set_cpus_allowed_common`.
> Every file, all827 functions. No file is complete.
> Raw evidence: `results/sch-nonnull-transport-20261016-01/`.

Recorded command/input/tool observations:

- `sch-nonnull-transport-20261016-01/null-controls/guards.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/sch-nonnull-transport-20261016-01/null-after.so -passes=ebpfos-checked-null-uses,verify /workspaces/repository/results/sch-nonnull-transport-20261016-01/null-controls/input.bc -o /workspaces/repository/results/sch-nonnull-transport-20261016-01/null-controls/guards.bc
- `sch-nonnull-transport-20261016-01/null-controls-final/guard-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `sch-nonnull-transport-20261016-01/null-controls-final/guard-ir.log`: !6 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !8, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `sch-nonnull-transport-20261016-01/field-controls.log.gz`: LLVM ERROR: BTF and LLVM pointer storage sizes differ
- `sch-nonnull-transport-20261016-01/null-controls.log.gz`: subprocess.CalledProcessError: Command '['opt-18', '-load-pass-plugin=/workspaces/repository/.build/sch-nonnull-transport-20261016-01/null-after.so', '-passes=ebpfos-checked-null-uses,verify', '/workspaces/repository/results/sch-nonnull-transport-20261016-01/null-controls/input.bc', '-o', '/workspaces/repository/results/sch-nonnull-transport-20261016-01/null-controls/guards.bc']' died with <Signals.SIGABRT: 6>.
- `sch-nonnull-transport-20261016-01/current-functions.json.gz`: [0].status=emitted
- `sch-nonnull-transport-20261016-01/current-functions.json.gz`: [0].site.status=prepared
- `sch-nonnull-transport-20261016-01/current-functions.json.gz`: [1].status=emitted
- `sch-nonnull-transport-20261016-01/controlled-kvm/compiled/summary.json.gz`: cold_failures=0
- `sch-nonnull-transport-20261016-01/controlled-kvm/compiled/summary.json.gz`: errors=0
- `sch-nonnull-transport-20261016-01/controlled-kvm/compiled/summary.json.gz`: injected_failure=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4,093 regular files and read 1,798 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sch-nonnull-transport-20261016-01/before-kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-nonnull-transport-20261016-01/before-kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-nonnull-transport-20261016-01/before-kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-nonnull-transport-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-nonnull-transport-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-nonnull-transport-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-nonnull-transport-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sch-nonnull-transport-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

15 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sch-nonnull-transport-20261016-01.001.csv](sch-nonnull-transport-20261016-01.001.csv), [sch-nonnull-transport-20261016-01.002.csv](sch-nonnull-transport-20261016-01.002.csv), [sch-nonnull-transport-20261016-01.003.csv](sch-nonnull-transport-20261016-01.003.csv), [sch-nonnull-transport-20261016-01.004.csv](sch-nonnull-transport-20261016-01.004.csv), [sch-nonnull-transport-20261016-01.005.csv](sch-nonnull-transport-20261016-01.005.csv), [sch-nonnull-transport-20261016-01.006.csv](sch-nonnull-transport-20261016-01.006.csv), [sch-nonnull-transport-20261016-01.007.csv](sch-nonnull-transport-20261016-01.007.csv).
