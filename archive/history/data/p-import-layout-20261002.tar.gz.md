# p-import-layout-20261002.tar.gz

Recorded 2026-10-10 from `results/p-import-layout-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/import-layout/summary.md](../../../docs/history/retired-archive/experiments/p-planner/import-layout/summary.md):

> The same-build object DWARF contains full direct pointee layouts for the
> planner's imported `bio`, `page`, and `net_device` pointers. `pahole` prints
> identical size, member type, offset, and bitfield layout from consumer and
> provider objects for **5/5 aggregate pointer pairs** across brd, pipe and
> dummy. One `u64 *` pair has a typedef rather than an aggregate layout; two
> `const void *` pairs have no pointee layout to compare. The per-pair report
> and original `pahole` dumps are in `results/p-import-layout-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-import-layout-20261002/fixture-result/import-layout-checks.tsv`: counts.status.aggregate_layout_mismatch=1
- `p-import-layout-20261002/import-layout-checks.tsv`: rows=8
- `p-import-layout-20261002/import-layout-checks.tsv`: counts.status.aggregate_layout_match=5
- `p-import-layout-20261002/import-layout-checks.tsv`: counts.status.nonaggregate_or_missing_layout=1
- `p-import-layout-20261002.tar.gz:artifact-counts`: regular_files=23
- `p-import-layout-20261002.tar.gz:artifact-counts`: member_bytes=95366
- `p-import-layout-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 23 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-import-layout-20261002.tar.gz.001.csv](p-import-layout-20261002.tar.gz.001.csv), [p-import-layout-20261002.tar.gz.header-audit.csv](p-import-layout-20261002.tar.gz.header-audit.csv).
