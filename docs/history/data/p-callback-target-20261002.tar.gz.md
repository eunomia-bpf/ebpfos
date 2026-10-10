# p-callback-target-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-callback-target-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-layout/callback-targets.md](../../../docs/history/retired-experiments/p-planner/import-layout/callback-targets.md):

> Raw reports, dumps, and the negative fixture are under
> `results/p-callback-target-20261002/`. Reproduce with:

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-callback-target-20261002/fixture/targets/callback-target-checks.tsv`: counts.status.definition_mismatch=1
- `p-callback-target-20261002/fixture/targets/callback-target-checks.tsv`: small_rows[0].status=definition_mismatch
- `p-callback-target-20261002/fixture/layouts.tsv`: counts.status.aggregate_layout_match=1
- `p-callback-target-20261002/fixture/layouts.tsv`: small_rows[0].status=aggregate_layout_match
- `p-callback-target-20261002/fixture/targets/callback-target-checks.tsv`: counts.kind.struct=1
- `p-callback-target-20261002/fixture/audit/typedef-member-checks.tsv`: counts.status.typedef_match=1
- `p-callback-target-20261002/callback-target-checks.tsv`: small_rows[1].status=definition_match
- `p-callback-target-20261002/callback-target-checks.tsv`: small_rows[2].status=definition_match
- `p-callback-target-20261002/callback-target-checks.tsv`: small_rows[3].status=definition_match
- `p-callback-target-20261002/callback-target-checks.tsv`: small_rows[4].status=definition_match
- `p-callback-target-20261002/callback-target-checks.tsv`: small_rows[5].status=definition_match
- `p-callback-target-20261002/callback-target-checks.tsv`: small_rows[6].status=definition_match

The extract contains 204 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-callback-target-20261002.tar.gz.key-001.csv](p-callback-target-20261002.tar.gz.key-001.csv).
