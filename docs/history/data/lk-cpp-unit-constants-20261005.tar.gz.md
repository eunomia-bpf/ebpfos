# lk-cpp-unit-constants-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-unit-constants-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Actual Clang/source and C++ U-cut controls pass twenty native result cases and
> retain one ELF object symbol per constant. ABI, writable-state refusal, legacy
> entries and typed admission-root controls pass, including the rebuilt publication
> pass from `fbf1d53a` (standard subprogram text). Raw
> `results/lk-cpp-unit-constants-20261005/`; intermediate missing-PIC and invalid
> negative initializer failures are retained as harness issues. No removed
> generator restored/called. No new KVM loads/admissions/costs or canonical running
> count. Latest retained fixture: 2 active/6 cumulative programs, 3 admitted global
> members (0 static), duplication 4/3; body-inclusive costs 2.77/18.75/18.48 ns
> native/owned/borrowed, BusyBox composed 0. Full linked cohort remains unmeasured.

Recorded command/input/tool observations:

- `lk-cpp-unit-constants-20261005/legacy/controls.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `lk-cpp-unit-constants-20261005/legacy/controls.log`: !8 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `lk-cpp-unit-constants-20261005/legacy/controls.log`: !10 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `lk-cpp-unit-constants-20261005/legacy/controls.log`: component member address identity mismatch or unavailable: shared
- `lk-cpp-unit-constants-20261005/legacy/controls.log`: component unit ABI mismatch: shared
- `lk-cpp-unit-constants-20261005/legacy/units.tsv`: rows=3
- `lk-cpp-unit-constants-20261005/legacy/typed-layout.tsv`: rows=5
- `lk-cpp-unit-constants-20261005/legacy/layout.tsv`: rows=3
- `lk-cpp-unit-constants-20261005.tar.gz:artifact-counts`: member_bytes=262303
- `lk-cpp-unit-constants-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8
- `lk-cpp-unit-constants-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 79 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-cpp-unit-constants-20261005/legacy/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-cpp-unit-constants-20261005.tar.gz.001.csv](lk-cpp-unit-constants-20261005.tar.gz.001.csv).
