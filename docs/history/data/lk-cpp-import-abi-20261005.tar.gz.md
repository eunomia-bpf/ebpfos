# lk-cpp-import-abi-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-import-abi-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Actual Clang signed-char/byval cases preserve extension/alignment for existing,
> recreated and named imports; mismatches refuse. U cut/I counted-native controls,
> unit assembly and manifest planning pass. Raw
> `results/lk-cpp-import-abi-20261005/{actual-final,cut-final,units,plan}`. Initial
> malformed LLVM test syntax/missing harness input are retained as harness
> failures, not ABI/execution evidence. No deleted generators restored/called.
> No fresh KVM loads/admissions/costs or unified R running gain. Latest retained
> scalar fixture: 2 active/6 cumulative loads, 3 admitted/executed global members,
> duplication 4/3, TSC body-inclusive 2.77/18.75/18.48 ns native/owned/borrowed,
> BusyBox composed zero. General L1 contract-call lowering/publication and full
> linked-cohort execution remain open; this step adds no scalar-only restriction.

Recorded command/input/tool observations:

- `lk-cpp-import-abi-20261005/actual-final/controls.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `lk-cpp-import-abi-20261005/actual-final/controls.log`: !8 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `lk-cpp-import-abi-20261005/actual-final/controls.log`: !10 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `lk-cpp-import-abi-20261005/before/return-abi.log`: /workspaces/repository/.build/lk-component-linker/link: /tmp/lk-cpp-cut-7wc9vcmc/bad.ll:7:17: error: expected type
- `lk-cpp-import-abi-20261005/after.log`: libbpf: failed to find BTF for extern 'foo' [5] section: -2
- `lk-cpp-import-abi-20261005/before/NOTE.md`: The initial return-attribute fixture placed signext before declaration metadata, which is invalid LLVM syntax. This run diagnoses a test harness error, not an observed ABI rejection or successful binding. The corrected fixture and actual signed-char/byval controls are under after/ and actual/.
- `lk-cpp-import-abi-20261005.tar.gz:artifact-counts`: member_bytes=202647
- `lk-cpp-import-abi-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `lk-cpp-import-abi-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 57 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-cpp-import-abi-20261005/units/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-cpp-import-abi-20261005.tar.gz.001.csv](lk-cpp-import-abi-20261005.tar.gz.001.csv).
