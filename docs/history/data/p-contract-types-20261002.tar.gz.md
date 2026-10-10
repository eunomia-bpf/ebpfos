# p-contract-types-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-contract-types-20261002.tar.gz.header-audit.csv](p-contract-types-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-contract-types-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 598,016 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/contract-types/summary.md](../../../docs/history/retired-experiments/p-planner/contract-types/summary.md):

> The four-target planner now accepts the matching Kbuild object directory and
> places its native import C declaration and direct aggregate layout evidence
> beside each local and combined `handle_call` import in `contract.yaml`.
> Across 28 contract import occurrences, all 28 C declarations match their
> provider definitions at type-name level. Twelve occurrences have matching
> direct aggregate layouts, eight have `const void *`, and eight have no pointer
> argument or return. Two of the aggregate occurrences also have a `u64 *`
> typedef result. The underlying audit has five distinct consumer/provider
> aggregate pairs. The raw per-pair reports and
> `pahole` dumps are under `results/p-contract-types-20261002/raw/import-types/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-contract-types-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-contract-types-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-contract-types-20261002/raw/discovery.tsv`: counts.kind.callback=266
- `p-contract-types-20261002/raw/discovery.tsv`: counts.kind.syscall_table=369
- `p-contract-types-20261002/raw/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-contract-types-20261002/raw/discovery.tsv`: counts.kind.module_import=298
- `p-contract-types-20261002/generated/discovery-summary.tsv`: counts.kind.exported_symbol=1
- `p-contract-types-20261002/generated/discovery-summary.tsv`: counts.kind.ops_table=1
- `p-contract-types-20261002/generated/discovery-summary.tsv`: counts.kind.callback_unresolved=1
- `p-contract-types-20261002/generated/discovery-summary.tsv`: counts.kind.syscall_table=1
- `p-contract-types-20261002/generated/discovery-summary.tsv`: counts.kind.module_import=1
- `p-contract-types-20261002/generated/discovery-summary.tsv`: counts.kind.callback=1

The extract contains 8,873 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 28 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-contract-types-20261002.tar.gz.key-001.csv](p-contract-types-20261002.tar.gz.key-001.csv), [p-contract-types-20261002.tar.gz.key-002.csv](p-contract-types-20261002.tar.gz.key-002.csv).
