# p-typedef-member-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-typedef-member-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-layout/callback-targets.md](../../../docs/history/retired-experiments/p-planner/import-layout/callback-targets.md):

> ```sh
> python3 tools/componentizer/plan/import_callback_target_compare.py \
>   --members results/p-typedef-member-20261002/typedef-member-checks.tsv \
>   --build results/p-planner-20261001/build \
>   --out results/p-callback-target-20261002
> ```

From [docs/history/retired-experiments/p-planner/import-layout/typedef-members.md](../../../docs/history/retired-experiments/p-planner/import-layout/typedef-members.md):

> Raw per-occurrence declarations and the mismatch fixture are in
> `results/p-typedef-member-20261002/`. Reproduce with:

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-typedef-member-20261002/fixture/layouts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-typedef-member-20261002/fixture/audit/typedef-member-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-typedef-member-20261002/typedef-member-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-typedef-member-20261002.tar.gz.key-001.csv](p-typedef-member-20261002.tar.gz.key-001.csv).
