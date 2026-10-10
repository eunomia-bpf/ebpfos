# p-import-layout-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-import-layout-20261002.tar.gz.header-audit.csv](p-import-layout-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-import-layout-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-layout/summary.md](../../../docs/history/retired-experiments/p-planner/import-layout/summary.md):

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
- `p-import-layout-20261002/fixture-result/import-layout-checks.tsv`: small_rows[0].status=aggregate_layout_mismatch
- `p-import-layout-20261002/import-layout-checks.tsv`: counts.status.aggregate_layout_match=5
- `p-import-layout-20261002/import-layout-checks.tsv`: counts.status.nonaggregate_or_missing_layout=1
- `p-import-layout-20261002/import-layout-checks.tsv`: counts.status.void_pointee=2
- `p-import-layout-20261002/import-layout-checks.tsv`: small_rows[0].status=aggregate_layout_match
- `p-import-layout-20261002/import-layout-checks.tsv`: small_rows[1].status=aggregate_layout_match
- `p-import-layout-20261002/import-layout-checks.tsv`: small_rows[2].status=aggregate_layout_match
- `p-import-layout-20261002/import-layout-checks.tsv`: small_rows[6].status=void_pointee
- `p-import-layout-20261002/import-layout-checks.tsv`: small_rows[7].status=void_pointee
- `p-import-layout-20261002/fixture-prototypes.tsv`: counts.status.c_prototype_match=1
- `p-import-layout-20261002/fixture-prototypes.tsv`: small_rows[0].status=c_prototype_match

The extract contains 113 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 23 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-import-layout-20261002.tar.gz.key-001.csv](p-import-layout-20261002.tar.gz.key-001.csv).
