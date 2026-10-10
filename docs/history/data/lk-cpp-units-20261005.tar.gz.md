# lk-cpp-units-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-units-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 344,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> R's retained C++ lowering/entry validator passes on the three existing canonical
> VMA units (two entries/one helper, five global ELF functions). Preserve every
> selected entry and global member through internalization; do not hardcode the
> former single `ebpfos_function_entry`. Actual C++ U/R host fixture controls pass,
> including global/static policy and context entries. Raw
> `results/lk-cpp-units-20261005/`. No deleted generator was restored/called. This
> does not emit L1 contract calls or publish components. No fresh KVM/admission/R
> gain: historical 29 active/32 cumulative loads, 30 admitted, 28 initially composed;
> old 50–60/960–1,170 ns call-plus-helper, duplication 1.071.

Recorded command/input/tool observations:

- `lk-cpp-units-20261005/controls.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `lk-cpp-units-20261005/controls.log`: !8 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `lk-cpp-units-20261005/controls.log`: !10 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `lk-cpp-units-20261005/verification.txt`: Linux VMA: three canonical cached units; three global members and two entries; C++ lowering and entry ABI validation pass. Pre-lowering llc failure retained.
- `lk-cpp-units-20261005/controls.log`: component member address identity mismatch or unavailable: shared
- `lk-cpp-units-20261005/units.tsv`: rows=3
- `lk-cpp-units-20261005/verification.txt`: PASS: C++ U/R unit assembly; native/context metadata, global/static linkage, single helper ELF body, host native ABI calls; identity/ABI/state refusals.
- `lk-cpp-units-20261005/verification.txt`: PASS: existing C++ entry, manifest, cut-import, package and binary image-BTF controls.
- `lk-cpp-units-20261005.tar.gz:artifact-counts`: member_bytes=423376
- `lk-cpp-units-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `lk-cpp-units-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 46 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-cpp-units-20261005/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-cpp-units-20261005.tar.gz.001.csv](lk-cpp-units-20261005.tar.gz.001.csv).
